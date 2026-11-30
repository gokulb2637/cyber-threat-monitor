from datetime import datetime, timezone
from modules.ip_analyzer import IPAnalyzer, validate_ip_string


def test_validate_ip_string():
    is_valid, ip = validate_ip_string("198.51.100.45")
    assert is_valid is True
    assert ip == "198.51.100.45"

    is_valid_bad, err = validate_ip_string("999.1.2.3")
    assert is_valid_bad is False


def test_ip_analyzer_blacklisted_match():
    blocked_map = {
        "198.51.100.45": "Simulated external vulnerability scanner"
    }
    analyzer = IPAnalyzer(blocked_ip_map=blocked_map)

    logs = [
        {
            "timestamp": datetime(2026, 2, 24, 12, 0, 0, tzinfo=timezone.utc),
            "source_ip": "198.51.100.45",
            "event_type": "HTTP_REQUEST",
        },
        {
            "timestamp": datetime(2026, 2, 24, 12, 1, 0, tzinfo=timezone.utc),
            "source_ip": "10.0.0.1",
            "event_type": "HTTP_REQUEST",
        },
    ]

    incidents = analyzer.analyze(logs)
    assert len(incidents) == 1
    assert incidents[0]["source_ip"] == "198.51.100.45"
    assert incidents[0]["incident_type"] == "BLACKLISTED_IP"
    assert "Simulated external vulnerability scanner" in incidents[0]["description"]


def test_ip_analyzer_no_match():
    blocked_map = {"198.51.100.45": "Test"}
    analyzer = IPAnalyzer(blocked_ip_map=blocked_map)

    logs = [
        {
            "timestamp": datetime(2026, 2, 24, 12, 0, 0, tzinfo=timezone.utc),
            "source_ip": "10.0.0.1",
            "event_type": "HTTP_REQUEST",
        }
    ]

    incidents = analyzer.analyze(logs)
    assert len(incidents) == 0
