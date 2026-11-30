from datetime import datetime, timezone, timedelta
from modules.access_analyzer import UnusualAccessAnalyzer


def test_excessive_requests_detection():
    analyzer = UnusualAccessAnalyzer({
        "EXCESSIVE_REQUESTS": {"threshold": 20, "time_window": 60, "is_enabled": True, "severity": "HIGH"}
    })
    base_time = datetime(2026, 2, 24, 14, 0, 0, tzinfo=timezone.utc)

    # 25 requests in 30 seconds from same IP
    logs = [
        {
            "timestamp": base_time + timedelta(seconds=i),
            "source_ip": "172.16.0.50",
            "event_type": "HTTP_REQUEST",
            "requested_resource": "/api/data",
        }
        for i in range(25)
    ]

    incidents = analyzer.analyze(logs)
    excessive = [inc for inc in incidents if inc["incident_type"] == "EXCESSIVE_REQUESTS"]
    assert len(excessive) == 1
    assert excessive[0]["source_ip"] == "172.16.0.50"


def test_repeated_access_denied_detection():
    analyzer = UnusualAccessAnalyzer({
        "REPEATED_ACCESS_DENIED": {"threshold": 5, "time_window": 120, "is_enabled": True, "severity": "MEDIUM"}
    })
    base_time = datetime(2026, 2, 24, 14, 0, 0, tzinfo=timezone.utc)

    logs = [
        {
            "timestamp": base_time + timedelta(seconds=i * 10),
            "source_ip": "172.16.0.99",
            "event_type": "ACCESS_DENIED",
            "status_code": 403,
            "requested_resource": "/admin/secret",
        }
        for i in range(6)
    ]

    incidents = analyzer.analyze(logs)
    denied_incs = [inc for inc in incidents if inc["incident_type"] == "REPEATED_ACCESS_DENIED"]
    assert len(denied_incs) == 1
    assert denied_incs[0]["source_ip"] == "172.16.0.99"


def test_excessive_distinct_resources_detection():
    analyzer = UnusualAccessAnalyzer({
        "EXCESSIVE_RESOURCES": {"threshold": 10, "time_window": 60, "is_enabled": True, "severity": "MEDIUM"}
    })
    base_time = datetime(2026, 2, 24, 14, 0, 0, tzinfo=timezone.utc)

    logs = [
        {
            "timestamp": base_time + timedelta(seconds=i * 2),
            "source_ip": "172.16.0.77",
            "event_type": "HTTP_REQUEST",
            "requested_resource": f"/endpoint/{i}",
        }
        for i in range(12)
    ]

    incidents = analyzer.analyze(logs)
    scan_incs = [inc for inc in incidents if inc["incident_type"] == "EXCESSIVE_RESOURCES"]
    assert len(scan_incs) == 1
    assert scan_incs[0]["source_ip"] == "172.16.0.77"
