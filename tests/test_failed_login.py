from datetime import datetime, timezone, timedelta
from modules.failed_login import FailedLoginDetector


def test_failed_login_brute_force_detected():
    detector = FailedLoginDetector(threshold=5, time_window_seconds=60)
    base_time = datetime(2026, 2, 24, 12, 0, 0, tzinfo=timezone.utc)

    # 6 failed logins within 30 seconds
    logs = [
        {
            "timestamp": base_time + timedelta(seconds=i * 5),
            "source_ip": "192.168.1.100",
            "username": f"user_{i}",
            "event_type": "LOGIN_FAILED",
        }
        for i in range(6)
    ]

    incidents = detector.analyze(logs)
    assert len(incidents) == 1
    assert incidents[0]["source_ip"] == "192.168.1.100"
    assert incidents[0]["incident_type"] == "BRUTE_FORCE"
    assert incidents[0]["severity"] == "HIGH"
    assert int(incidents[0]["observed_value"]) >= 5


def test_failed_login_below_threshold():
    detector = FailedLoginDetector(threshold=5, time_window_seconds=60)
    base_time = datetime(2026, 2, 24, 12, 0, 0, tzinfo=timezone.utc)

    # Only 3 failed logins
    logs = [
        {
            "timestamp": base_time + timedelta(seconds=i * 5),
            "source_ip": "192.168.1.100",
            "username": "admin",
            "event_type": "LOGIN_FAILED",
        }
        for i in range(3)
    ]

    incidents = detector.analyze(logs)
    assert len(incidents) == 0


def test_failed_login_spread_over_time():
    detector = FailedLoginDetector(threshold=5, time_window_seconds=60)
    base_time = datetime(2026, 2, 24, 12, 0, 0, tzinfo=timezone.utc)

    # 5 failed logins, but spaced 30 seconds apart (spanning 120s > 60s window)
    logs = [
        {
            "timestamp": base_time + timedelta(seconds=i * 30),
            "source_ip": "192.168.1.100",
            "username": "admin",
            "event_type": "LOGIN_FAILED",
        }
        for i in range(5)
    ]

    incidents = detector.analyze(logs)
    assert len(incidents) == 0
