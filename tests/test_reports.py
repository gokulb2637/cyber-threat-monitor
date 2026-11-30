import pytest
from pathlib import Path
from datetime import datetime, timezone
from app import create_app
from database.db import db
from database.models import User, Log, Incident, ReportHistory
from modules.report_generator import ReportGenerator


@pytest.fixture
def app(tmp_path):
    app = create_app("testing")
    app.config["REPORT_FOLDER"] = tmp_path / "reports"
    with app.app_context():
        db.create_all()
        user = User(username="admin", role="Administrator")
        user.set_password("admin")
        db.session.add(user)

        # Seed sample log and incident
        log = Log(
            timestamp=datetime.now(timezone.utc),
            source_ip="192.168.1.10",
            event_type="LOGIN_FAILED",
            requested_resource="/login",
            status_code=401,
            raw_message="Test failed login",
        )
        inc = Incident(
            incident_type="BRUTE_FORCE",
            source_ip="192.168.1.10",
            severity="HIGH",
            detection_method="RULE_BASED",
            description="Brute force test incident",
            first_detected=datetime.now(timezone.utc),
            last_detected=datetime.now(timezone.utc),
            status="Open",
        )
        db.session.add(log)
        db.session.add(inc)
        db.session.commit()

        yield app
        db.session.remove()
        db.drop_all()


def test_gather_report_metrics(app):
    with app.app_context():
        metrics = ReportGenerator.gather_report_metrics()
        assert metrics["total_logs"] >= 1
        assert metrics["failed_logins"] >= 1
        assert metrics["total_incidents"] >= 1
        assert metrics["severity_counts"]["HIGH"] >= 1


def test_generate_csv_report(app, tmp_path):
    with app.app_context():
        metrics = ReportGenerator.gather_report_metrics()
        csv_path = tmp_path / "test_report.csv"
        content = ReportGenerator.generate_csv(metrics, output_path=csv_path)

        assert csv_path.exists()
        assert "CYBERSECURITY SOC MONITORING REPORT" in content
        assert "Brute force test incident" in content


def test_generate_pdf_report(app, tmp_path):
    with app.app_context():
        metrics = ReportGenerator.gather_report_metrics()
        pdf_path = tmp_path / "test_report.pdf"
        output_file = ReportGenerator.generate_pdf(metrics, output_path=str(pdf_path))

        assert Path(output_file).exists()
        assert Path(output_file).stat().st_size > 1000  # valid PDF generated
