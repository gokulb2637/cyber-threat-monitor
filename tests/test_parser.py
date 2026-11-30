import pytest
from datetime import datetime
from modules.log_parser import LogParser, is_valid_ip, parse_timestamp, categorize_event


def test_is_valid_ip():
    assert is_valid_ip("192.168.1.1") is True
    assert is_valid_ip("10.0.0.254") is True
    assert is_valid_ip("2001:0db8:85a3:0000:0000:8a2e:0370:7334") is True
    assert is_valid_ip("999.999.999.999") is False
    assert is_valid_ip("not-an-ip") is False
    assert is_valid_ip("") is False
    assert is_valid_ip(None) is False


def test_parse_timestamp():
    dt1 = parse_timestamp("24/Feb/2026:18:21:40 +0000")
    assert dt1.year == 2026
    assert dt1.month == 2
    assert dt1.day == 24

    dt2 = parse_timestamp("2026-02-24 18:21:40")
    assert dt2.hour == 18
    assert dt2.minute == 21


def test_categorize_event():
    ev1, cat1 = categorize_event("POST", "/login", 401, "LOGIN_FAILED", "Failed password for admin")
    assert ev1 == "LOGIN_FAILED"
    assert cat1 == "AUTHENTICATION"

    ev2, cat2 = categorize_event("GET", "/admin/secret", 403, None, "Forbidden resource")
    assert ev2 == "ACCESS_DENIED"
    assert cat2 == "ACCESS_CONTROL"

    ev3, cat3 = categorize_event("POST", "/api/login", 200, None, "Login successful")
    assert ev3 == "LOGIN_SUCCESS"

    ev4, cat4 = categorize_event("GET", "/index.html", 200, None, "OK")
    assert ev4 == "HTTP_REQUEST"


def test_parse_apache_combined():
    line = '192.168.1.10 - frank [24/Feb/2026:18:21:40 +0000] "GET /index.html HTTP/1.1" 200 2326 "http://example.com" "Mozilla/5.0"'
    record = LogParser.parse_web_log_line(line)
    assert record is not None
    assert record["source_ip"] == "192.168.1.10"
    assert record["username"] == "frank"
    assert record["http_method"] == "GET"
    assert record["requested_resource"] == "/index.html"
    assert record["status_code"] == 200
    assert record["event_type"] == "HTTP_REQUEST"


def test_parse_nginx_access():
    line = '10.0.0.5 - - [24/Feb/2026:18:22:00 +0000] "POST /login HTTP/1.1" 401 123 "-" "curl/7.68.0"'
    record = LogParser.parse_web_log_line(line)
    assert record is not None
    assert record["source_ip"] == "10.0.0.5"
    assert record["username"] is None
    assert record["status_code"] == 401
    assert record["event_type"] == "LOGIN_FAILED"


def test_parse_csv_logs():
    csv_content = """timestamp,source_ip,username,http_method,requested_resource,status_code,event_type,raw_message
2026-02-24 18:21:40,192.168.1.50,admin,POST,/login,401,LOGIN_FAILED,Failed password for admin
2026-02-24 18:21:45,192.168.1.50,admin,POST,/login,200,LOGIN_SUCCESS,Successful login
"""
    records, errors, total, parsed, invalid = LogParser.parse_file_content(csv_content, "sample.csv")
    assert total == 2
    assert parsed == 2
    assert invalid == 0
    assert len(records) == 2
    assert records[0]["event_type"] == "LOGIN_FAILED"
    assert records[1]["event_type"] == "LOGIN_SUCCESS"


def test_parse_empty_and_invalid():
    # Empty
    records, errors, total, parsed, invalid = LogParser.parse_file_content("", "empty.log")
    assert total == 0
    assert parsed == 0

    # Malformed line
    malformed = "THIS IS NOT A VALID LOG LINE AT ALL"
    records, errors, total, parsed, invalid = LogParser.parse_file_content(malformed, "broken.log")
    assert total == 1
    assert parsed == 0
    assert invalid == 1
    assert len(errors) == 1
