import io
import pytest
from pathlib import Path
from datetime import datetime, timezone
from app import create_app
from database.db import db
from database.models import User, UploadedFile, Log, Incident, Alert, BlockedIP, DetectionRule, ReportHistory
from database.seed import seed_database
from modules.ml_detector import MLAnomalyDetector


@pytest.fixture
def e2e_app(tmp_path):
    # Create isolated test environment with temporary filesystem & sqlite database
    test_db = tmp_path / "e2e_test.db"
    app = create_app("testing")
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{test_db.as_posix()}"
    app.config["UPLOAD_FOLDER"] = tmp_path / "uploads"
    app.config["REPORT_FOLDER"] = tmp_path / "reports"
    app.config["ML_MODEL_PATH"] = tmp_path / "test_isolation_forest.joblib"
    app.config["TESTING"] = True

    with app.app_context():
        db.create_all()
        seed_database()
        # Train initial ML model
        detector = MLAnomalyDetector(model_path=app.config["ML_MODEL_PATH"])
        detector.train_baseline(num_samples=1000)

        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def auth_client(e2e_app):
    client = e2e_app.test_client()
    # Authenticate as admin
    client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)
    return client


def test_e2e_workflow_normal_activity(auth_client, e2e_app):
    """TEST 1: Upload normal_activity.log. Verify parsing and that no high severity attacks are flagged."""
    sample_file = Path("sample_logs/normal_activity.log")
    assert sample_file.exists(), "sample_logs/normal_activity.log must exist"

    with open(sample_file, "rb") as f:
        file_bytes = f.read()

    res = auth_client.post(
        "/upload",
        data={"log_file": (io.BytesIO(file_bytes), "normal_activity.log")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200

    with e2e_app.app_context():
        logs_count = Log.query.count()
        assert logs_count >= 100
        # Normal traffic should not trigger CRITICAL or HIGH brute-force attacks
        bf_incidents = Incident.query.filter_by(incident_type="BRUTE_FORCE").count()
        assert bf_incidents == 0


def test_e2e_workflow_brute_force(auth_client, e2e_app):
    """TEST 2: Upload brute_force_attack.log. Verify brute force incident, alert, High severity, and dashboard reflection."""
    sample_file = Path("sample_logs/brute_force_attack.log")
    assert sample_file.exists()

    with open(sample_file, "rb") as f:
        file_bytes = f.read()

    res = auth_client.post(
        "/upload",
        data={"log_file": (io.BytesIO(file_bytes), "brute_force_attack.log")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200

    with e2e_app.app_context():
        # Verify brute force incident for attacker IP
        bf_inc = Incident.query.filter_by(incident_type="BRUTE_FORCE", source_ip="192.168.1.188").first()
        assert bf_inc is not None
        assert bf_inc.severity == "HIGH"
        assert int(bf_inc.observed_value) >= 5

        # Verify alert
        alert = Alert.query.filter_by(incident_id=bf_inc.id).first()
        assert alert is not None
        assert alert.severity == "HIGH"
        assert alert.is_read is False

    # Verify Dashboard API reflects these numbers
    res_stats = auth_client.get("/api/statistics")
    stats = res_stats.get_json()
    assert stats["total_incidents"] >= 1
    assert stats["failed_logins"] >= 20


def test_e2e_workflow_suspicious_ip(auth_client, e2e_app):
    """TEST 3: Add test IP to blacklist, upload matching log, verify detection & alert."""
    test_bad_ip = "198.51.100.200"
    
    # 1. Add IP to blacklist
    res_add = auth_client.post("/ip-management/add", data={
        "ip_address": test_bad_ip,
        "reason": "Test malicious probe bot",
    }, follow_redirects=True)
    assert res_add.status_code == 200

    # 2. Upload log containing that IP
    log_content = f"""timestamp,source_ip,username,http_method,requested_resource,status_code,event_type,raw_message
2026-02-24 12:00:00,{test_bad_ip},-,GET,/admin/config.php,403,ACCESS_DENIED,Malicious probe
"""
    res_upload = auth_client.post(
        "/upload",
        data={"log_file": (io.BytesIO(log_content.encode("utf-8")), "bad_ip.csv")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res_upload.status_code == 200

    with e2e_app.app_context():
        inc = Incident.query.filter_by(incident_type="BLACKLISTED_IP", source_ip=test_bad_ip).first()
        assert inc is not None
        assert inc.severity == "HIGH"
        assert "Test malicious probe bot" in inc.description


def test_e2e_workflow_unusual_access(auth_client, e2e_app):
    """TEST 4: Upload unusual_access.log, verify excessive request / scan detection."""
    sample_file = Path("sample_logs/unusual_access.log")
    assert sample_file.exists()

    with open(sample_file, "rb") as f:
        file_bytes = f.read()

    res = auth_client.post(
        "/upload",
        data={"log_file": (io.BytesIO(file_bytes), "unusual_access.log")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert res.status_code == 200

    with e2e_app.app_context():
        excessive = Incident.query.filter(
            Incident.source_ip == "172.16.50.12",
            Incident.incident_type.in_(["EXCESSIVE_REQUESTS", "EXCESSIVE_RESOURCES"]),
        ).first()
        assert excessive is not None


def test_e2e_workflow_incident_management_lifecycle(auth_client, e2e_app):
    """TEST 6: Open incident, change status, add notes, verify persistence across requests."""
    with e2e_app.app_context():
        inc = Incident(
            incident_type="TEST_INCIDENT_TRIAGE",
            source_ip="10.10.10.10",
            severity="MEDIUM",
            detection_method="RULE_BASED",
            description="Testing incident investigation lifecycle",
            first_detected=datetime.now(timezone.utc),
            last_detected=datetime.now(timezone.utc),
            status="Open",
        )
        db.session.add(inc)
        db.session.commit()
        inc_id = inc.id

    # 1. Inspect details page
    res_page = auth_client.get(f"/incidents/{inc_id}")
    assert res_page.status_code == 200
    assert b"10.10.10.10" in res_page.data

    # 2. Change status to Investigating
    auth_client.post(f"/incidents/{inc_id}/status", data={"status": "Investigating"}, follow_redirects=True)

    # 3. Add investigation note
    auth_client.post(f"/incidents/{inc_id}/notes", data={"note": "Assigned to SOC tier 2 analyst."}, follow_redirects=True)

    # 4. Refresh & verify
    res_refreshed = auth_client.get(f"/incidents/{inc_id}")
    assert b"Investigating" in res_refreshed.data
    assert b"Assigned to SOC tier 2 analyst" in res_refreshed.data


def test_e2e_workflow_reports_pdf_and_csv(auth_client, e2e_app):
    """TEST 7: Generate daily security report, verify CSV and PDF downloads."""
    # 1. Generate PDF
    res_gen_pdf = auth_client.post("/reports/generate", data={"report_type": "PDF"}, follow_redirects=True)
    assert res_gen_pdf.status_code == 200

    # 2. Generate CSV
    res_gen_csv = auth_client.post("/reports/generate", data={"report_type": "CSV"}, follow_redirects=True)
    assert res_gen_csv.status_code == 200

    with e2e_app.app_context():
        pdf_rep = ReportHistory.query.filter_by(report_type="PDF").order_by(ReportHistory.generated_at.desc()).first()
        csv_rep = ReportHistory.query.filter_by(report_type="CSV").order_by(ReportHistory.generated_at.desc()).first()
        assert pdf_rep is not None
        assert csv_rep is not None
        pdf_id = pdf_rep.id
        csv_id = csv_rep.id

    # 3. Download PDF
    res_dl_pdf = auth_client.get(f"/reports/download/{pdf_id}")
    assert res_dl_pdf.status_code == 200
    assert res_dl_pdf.mimetype == "application/pdf"
    assert len(res_dl_pdf.data) > 1000

    # 4. Download CSV
    res_dl_csv = auth_client.get(f"/reports/download/{csv_id}")
    assert res_dl_csv.status_code == 200
    assert "text/csv" in res_dl_csv.mimetype
    assert b"CYBERSECURITY SOC MONITORING REPORT" in res_dl_csv.data
