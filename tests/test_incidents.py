import pytest
from datetime import datetime, timezone
from app import create_app
from database.db import db
from database.models import User, Incident, Alert, IncidentNote
from modules.alert_manager import AlertManager


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        user = User(username="admin", role="Administrator")
        user.set_password("admin")
        db.session.add(user)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_incident_creation_and_alert_generation(app):
    with app.app_context():
        detections = [
            {
                "source_ip": "192.168.1.55",
                "incident_type": "BRUTE_FORCE",
                "severity": "HIGH",
                "detection_method": "RULE_BASED",
                "description": "5 failed login attempts in 60s",
                "observed_value": "5",
                "threshold_value": "5",
                "first_detected": datetime.now(timezone.utc),
                "last_detected": datetime.now(timezone.utc),
            }
        ]

        incidents = AlertManager.process_detections(detections, username="Test Engine")
        assert len(incidents) == 1
        
        inc = incidents[0]
        assert inc.source_ip == "192.168.1.55"
        assert inc.severity == "HIGH"
        assert inc.status == "Open"

        # Verify alert was created
        alert = Alert.query.filter_by(incident_id=inc.id).first()
        assert alert is not None
        assert alert.severity == "HIGH"
        assert alert.is_read is False


def test_incident_status_update_and_notes(client, app):
    # Authenticate
    client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)

    with app.app_context():
        inc = Incident(
            incident_type="TEST_INCIDENT",
            source_ip="10.0.0.99",
            severity="MEDIUM",
            detection_method="RULE_BASED",
            description="Testing incident status changes",
            first_detected=datetime.now(timezone.utc),
            last_detected=datetime.now(timezone.utc),
            status="Open",
        )
        db.session.add(inc)
        db.session.commit()
        inc_id = inc.id

    # 1. Update status
    res = client.post(f"/incidents/{inc_id}/status", data={"status": "Investigating"}, follow_redirects=True)
    assert res.status_code == 200

    with app.app_context():
        updated = db.session.get(Incident, inc_id)
        assert updated.status == "Investigating"

    # 2. Add note
    res_note = client.post(f"/incidents/{inc_id}/notes", data={"note": "Assigned to SOC analyst for PCAP review."}, follow_redirects=True)
    assert res_note.status_code == 200

    with app.app_context():
        notes = IncidentNote.query.filter_by(incident_id=inc_id).all()
        assert len(notes) == 1
        assert "PCAP review" in notes[0].note
