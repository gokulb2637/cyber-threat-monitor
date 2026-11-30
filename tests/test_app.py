import io
import pytest
from app import create_app
from database.db import db
from database.models import User, BlockedIP, DetectionRule, Log


@pytest.fixture
def app(tmp_path):
    app = create_app("testing")
    app.config["UPLOAD_FOLDER"] = tmp_path / "uploads"
    with app.app_context():
        db.create_all()
        user = User(username="admin", role="Administrator")
        user.set_password("admin")
        db.session.add(user)

        # Seed a test detection rule
        rule = DetectionRule(
            rule_name="Test Rule",
            rule_type="FAILED_LOGIN",
            threshold=5,
            time_window=60,
            severity="HIGH",
            is_enabled=True,
        )
        db.session.add(rule)
        db.session.commit()

        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_statistics_and_charts_api(client):
    # Log in
    client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)

    # 1. Statistics API
    res_stats = client.get("/api/statistics")
    assert res_stats.status_code == 200
    data = res_stats.get_json()
    assert "total_logs" in data
    assert "critical_alerts" in data

    # 2. Event Trends API
    res_trends = client.get("/api/event-trends?interval=hourly")
    assert res_trends.status_code == 200
    assert "counts" in res_trends.get_json()

    # 3. Severity Distribution API
    res_sev = client.get("/api/severity-distribution")
    assert res_sev.status_code == 200
    assert "labels" in res_sev.get_json()

    # 4. Event Categories API
    res_cats = client.get("/api/event-categories")
    assert res_cats.status_code == 200
    assert "labels" in res_cats.get_json()


def test_upload_endpoint(client, app):
    client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)

    sample_csv = b"""timestamp,source_ip,username,http_method,requested_resource,status_code,event_type,raw_message
2026-02-24 10:00:00,10.0.0.1,alice,GET,/home,200,HTTP_REQUEST,Standard access
2026-02-24 10:00:05,10.0.0.2,admin,POST,/login,401,LOGIN_FAILED,Failed login attempt
"""
    data = {
        "log_file": (io.BytesIO(sample_csv), "test_upload.csv")
    }

    res = client.post("/upload", data=data, content_type="multipart/form-data", follow_redirects=True)
    assert res.status_code == 200
    assert b"Successfully processed" in res.data or b"test_upload.csv" in res.data

    with app.app_context():
        logs_count = Log.query.count()
        assert logs_count == 2


def test_ip_management_add_and_delete(client, app):
    client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)

    # 1. Add IP
    res_add = client.post("/ip-management/add", data={
        "ip_address": "198.51.100.99",
        "reason": "Simulated command and control node",
    }, follow_redirects=True)
    assert res_add.status_code == 200
    assert b"198.51.100.99" in res_add.data

    with app.app_context():
        ip_rec = BlockedIP.query.filter_by(ip_address="198.51.100.99").first()
        assert ip_rec is not None
        ip_id = ip_rec.id

    # 2. Delete IP
    res_del = client.post(f"/ip-management/delete/{ip_id}", follow_redirects=True)
    assert res_del.status_code == 200

    with app.app_context():
        assert BlockedIP.query.filter_by(ip_address="198.51.100.99").first() is None


def test_detection_rule_update(client, app):
    client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)

    with app.app_context():
        rule = DetectionRule.query.first()
        rule_id = rule.id

    res = client.post(f"/detection-rules/update/{rule_id}", data={
        "threshold": "10",
        "time_window": "120",
        "severity": "CRITICAL",
        "is_enabled": "on",
    }, follow_redirects=True)

    assert res.status_code == 200
    with app.app_context():
        updated = db.session.get(DetectionRule, rule_id)
        assert updated.threshold == 10.0
        assert updated.time_window == 120
        assert updated.severity == "CRITICAL"
