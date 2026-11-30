import re
import csv
import io
import ipaddress
from datetime import datetime, timezone


# Regex for Apache / Nginx Common and Combined Log Formats
# Example: 192.168.1.10 - frank [24/Feb/2026:18:21:40 +0000] "GET /index.html HTTP/1.1" 200 2326 "http://example.com" "Mozilla/5.0..."
APACHE_COMBINED_REGEX = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+(?P<user>\S+)\s+\[(?P<time>[^\]]+)\]\s+"(?P<method>[A-Z]+)\s+(?P<uri>\S+)\s*(?P<proto>[^"]+)?"\s+(?P<status>\d{3})\s+(?P<size>\S+)(?:\s+"(?P<referer>[^"]*)"\s+"(?P<agent>[^"]*)")?'
)

# Custom log format regex or comma-separated log format
# Example: 2026-02-24 18:21:40, 192.168.1.50, admin, LOGIN_FAILED, "Failed password for admin", 401
CUSTOM_LOG_REGEX = re.compile(
    r'^(?P<time>[\d\-]+[\sT][\d:\.]+Z?)[,\s|]+(?P<ip>[\d\.:a-fA-F]+)[,\s|]+(?:user=(?P<user>\S+)|(?P<user_raw>[^,\|\s]+))?[,\s|]*(?P<event>[A-Z_]+)?[,\s|]*(?:"(?P<msg>[^"]*)"|(?P<msg_raw>[^,\|]*))?(?:[,\s|]+(?P<status>\d{3}))?'
)


def is_valid_ip(ip_str):
    """Validates IPv4 or IPv6 address using Python's ipaddress module."""
    if not ip_str or ip_str == "-":
        return False
    try:
        ipaddress.ip_address(ip_str.strip())
        return True
    except ValueError:
        return False


def parse_timestamp(time_str):
    """Tries parsing timestamps in common formats."""
    if not time_str or time_str == "-":
        return datetime.now(timezone.utc)

    time_str = time_str.strip()

    # Formats to try
    formats = [
        "%d/%b/%Y:%H:%M:%S %z",       # Apache/Nginx standard
        "%d/%b/%Y:%H:%M:%S",          # Apache/Nginx without tz
        "%Y-%m-%d %H:%M:%S",          # ISO-like
        "%Y-%m-%d %H:%M:%S.%f",       # ISO-like with ms
        "%Y-%m-%dT%H:%M:%S",          # ISO-T
        "%Y-%m-%dT%H:%M:%S.%f",       # ISO-T with ms
        "%Y-%m-%dT%H:%M:%SZ",         # ISO-T Zulu
        "%Y-%m-%dT%H:%M:%S%z",        # ISO-T with offset
        "%Y/%m/%d %H:%M:%S",          # Slash date
        "%b %d %H:%M:%S",             # Syslog style
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(time_str, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue

    # Fallback: remove brackets or quotes
    cleaned = time_str.strip("[]'\"")
    for fmt in formats:
        try:
            dt = datetime.strptime(cleaned, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue

    return datetime.now(timezone.utc)


def categorize_event(http_method, resource, status_code, event_hint, raw_message):
    """Categorizes an event into standard types and categories."""
    raw_lower = (raw_message or "").lower()
    hint_upper = (event_hint or "").upper()

    # Explicit event hints
    if "LOGIN_FAIL" in hint_upper or "failed login" in raw_lower or "authentication failure" in raw_lower or "failed password" in raw_lower:
        return "LOGIN_FAILED", "AUTHENTICATION"

    if "LOGIN_SUCCESS" in hint_upper or "accepted password" in raw_lower or "login successful" in raw_lower or "session opened" in raw_lower:
        return "LOGIN_SUCCESS", "AUTHENTICATION"

    if "ACCESS_DENIED" in hint_upper or "forbidden" in raw_lower or "permission denied" in raw_lower or "access denied" in raw_lower:
        return "ACCESS_DENIED", "ACCESS_CONTROL"

    if "ACCESS_GRANTED" in hint_upper or "access granted" in raw_lower:
        return "ACCESS_GRANTED", "ACCESS_CONTROL"

    if "SUSPICIOUS" in hint_upper or "attack" in raw_lower or "exploit" in raw_lower or "sqli" in raw_lower or "xss" in raw_lower:
        return "SUSPICIOUS_ACTIVITY", "SECURITY"

    # Status-code based categorization
    if status_code is not None:
        if status_code in (401, 403):
            if resource and any(auth_kw in resource.lower() for auth_kw in ["/login", "/auth", "/signin", "/session"]):
                return "LOGIN_FAILED", "AUTHENTICATION"
            return "ACCESS_DENIED", "ACCESS_CONTROL"
        elif 200 <= status_code < 400:
            if resource and any(auth_kw in resource.lower() for auth_kw in ["/login", "/auth", "/signin"]):
                if http_method == "POST":
                    return "LOGIN_SUCCESS", "AUTHENTICATION"
            return "HTTP_REQUEST", "WEB_TRAFFIC"
        elif 400 <= status_code < 500:
            return "HTTP_REQUEST", "CLIENT_ERROR"
        elif status_code >= 500:
            return "HTTP_REQUEST", "SERVER_ERROR"

    if http_method:
        return "HTTP_REQUEST", "WEB_TRAFFIC"

    return "UNKNOWN", "GENERAL"


class LogParser:
    """Multi-format log parser with sanitization and error tracking."""

    @staticmethod
    def parse_csv(content_str):
        """Parses CSV formatted logs."""
        records = []
        errors = []
        reader = csv.DictReader(io.StringIO(content_str))

        # Check required columns
        fieldnames = [f.strip().lower() for f in (reader.fieldnames or [])]
        
        # Mapping helpers
        def find_field(row, possible_names):
            for name in possible_names:
                for k, v in row.items():
                    if k and k.strip().lower() == name:
                        return v.strip() if v else None
            return None

        line_num = 1
        for row in reader:
            line_num += 1
            try:
                ip = find_field(row, ["source_ip", "ip", "client_ip", "ip_address", "host"])
                if not ip or not is_valid_ip(ip):
                    errors.append(f"Line {line_num}: Invalid or missing IP '{ip}'")
                    continue

                time_val = find_field(row, ["timestamp", "time", "datetime", "date"])
                dt = parse_timestamp(time_val)

                user = find_field(row, ["username", "user", "account", "login"])
                if user == "-":
                    user = None

                method = find_field(row, ["http_method", "method", "verb"])
                resource = find_field(row, ["requested_resource", "resource", "uri", "url", "path"])
                status_raw = find_field(row, ["status_code", "status", "http_status", "code"])
                status_code = int(status_raw) if status_raw and status_raw.isdigit() else None
                event_hint = find_field(row, ["event_type", "event", "action", "type"])
                user_agent = find_field(row, ["user_agent", "agent"])
                raw_msg = find_field(row, ["raw_message", "message", "log", "msg"]) or str(dict(row))

                event_type, event_cat = categorize_event(method, resource, status_code, event_hint, raw_msg)

                records.append({
                    "timestamp": dt,
                    "source_ip": ip,
                    "username": user,
                    "http_method": method,
                    "requested_resource": resource,
                    "status_code": status_code,
                    "event_type": event_type,
                    "event_category": event_cat,
                    "user_agent": user_agent,
                    "raw_message": raw_msg,
                    "parsing_status": "SUCCESS",
                })
            except Exception as e:
                errors.append(f"Line {line_num}: Parsing exception - {str(e)}")

        return records, errors

    @staticmethod
    def parse_web_log_line(line):
        """Attempts to parse an Apache/Nginx line."""
        match = APACHE_COMBINED_REGEX.match(line.strip())
        if not match:
            return None

        data = match.groupdict()
        ip = data.get("ip")
        if not is_valid_ip(ip):
            return None

        dt = parse_timestamp(data.get("time"))
        user = data.get("user")
        if user == "-":
            user = None

        method = data.get("method")
        resource = data.get("uri")
        status_code = int(data.get("status")) if data.get("status") and data.get("status").isdigit() else None
        user_agent = data.get("agent")
        if user_agent == "-":
            user_agent = None

        event_type, event_cat = categorize_event(method, resource, status_code, None, line)

        return {
            "timestamp": dt,
            "source_ip": ip,
            "username": user,
            "http_method": method,
            "requested_resource": resource,
            "status_code": status_code,
            "event_type": event_type,
            "event_category": event_cat,
            "user_agent": user_agent,
            "raw_message": line.strip(),
            "parsing_status": "SUCCESS",
        }

    @staticmethod
    def parse_custom_log_line(line):
        """Attempts to parse custom comma/pipe separated lines or key-value syslog entries."""
        parts = [p.strip() for p in line.split(",") if p.strip()]
        if len(parts) >= 3:
            # Common pattern: timestamp, ip, user, event_type, message, status_code
            # Try to identify which part is IP
            ip_idx = -1
            for idx, p in enumerate(parts):
                clean_p = p.strip('"\' ')
                if is_valid_ip(clean_p):
                    ip_idx = idx
                    break

            if ip_idx != -1:
                ip = parts[ip_idx].strip('"\' ')
                dt = parse_timestamp(parts[0] if ip_idx > 0 else "")
                
                # Check for remaining parts
                user = None
                event_hint = None
                raw_msg = line.strip()
                status_code = None
                method = None
                resource = None

                for idx, p in enumerate(parts):
                    if idx == ip_idx:
                        continue
                    p_clean = p.strip('"\' ')
                    if p_clean.isdigit() and len(p_clean) == 3:
                        status_code = int(p_clean)
                    elif p_clean in ("GET", "POST", "PUT", "DELETE", "HEAD", "OPTIONS", "PATCH"):
                        method = p_clean
                    elif p_clean.startswith("/"):
                        resource = p_clean
                    elif p_clean.upper() in ("LOGIN_SUCCESS", "LOGIN_FAILED", "ACCESS_GRANTED", "ACCESS_DENIED", "HTTP_REQUEST", "SUSPICIOUS_ACTIVITY"):
                        event_hint = p_clean.upper()
                    elif not user and len(p_clean) < 32 and not any(ch in p_clean for ch in " /:"):
                        user = p_clean

                event_type, event_cat = categorize_event(method, resource, status_code, event_hint, raw_msg)

                return {
                    "timestamp": dt,
                    "source_ip": ip,
                    "username": user,
                    "http_method": method,
                    "requested_resource": resource,
                    "status_code": status_code,
                    "event_type": event_type,
                    "event_category": event_cat,
                    "user_agent": None,
                    "raw_message": raw_msg,
                    "parsing_status": "SUCCESS",
                }

        # Regex fallback
        match = CUSTOM_LOG_REGEX.match(line.strip())
        if match:
            data = match.groupdict()
            ip = data.get("ip")
            if is_valid_ip(ip):
                dt = parse_timestamp(data.get("time"))
                user = data.get("user") or data.get("user_raw")
                if user == "-":
                    user = None
                event_hint = data.get("event")
                msg = data.get("msg") or data.get("msg_raw") or line.strip()
                status_code = int(data.get("status")) if data.get("status") and data.get("status").isdigit() else None

                event_type, event_cat = categorize_event(None, None, status_code, event_hint, msg)

                return {
                    "timestamp": dt,
                    "source_ip": ip,
                    "username": user,
                    "http_method": None,
                    "requested_resource": None,
                    "status_code": status_code,
                    "event_type": event_type,
                    "event_category": event_cat,
                    "user_agent": None,
                    "raw_message": line.strip(),
                    "parsing_status": "SUCCESS",
                }

        return None

    @classmethod
    def parse_file_content(cls, content_str, filename=""):
        """Main parsing entrypoint: autodetects CSV vs standard line-by-line log format."""
        if not content_str or not content_str.strip():
            return [], ["Empty log file"], 0, 0, 0

        lines = [line for line in content_str.splitlines() if line.strip()]
        total_lines = len(lines)
        records = []
        errors = []

        # Check if CSV by header and extension
        first_line = lines[0].lower()
        if filename.endswith(".csv") or ("source_ip" in first_line or "timestamp" in first_line and "," in first_line):
            csv_records, csv_errors = cls.parse_csv(content_str)
            # data rows count is total_lines minus header
            csv_total = max(0, total_lines - 1)
            parsed_count = len(csv_records)
            invalid_count = max(0, csv_total - parsed_count)
            return csv_records, csv_errors, csv_total, parsed_count, invalid_count

        # Fallback to line-by-line parsing
        for idx, line in enumerate(lines, start=1):
            line_str = line.strip()
            if not line_str or line_str.startswith("#"):
                continue

            # 1. Try Apache / Nginx
            record = cls.parse_web_log_line(line_str)
            if not record:
                # 2. Try Custom comma/token format
                record = cls.parse_custom_log_line(line_str)

            if record:
                records.append(record)
            else:
                errors.append(f"Line {idx}: Unrecognized or malformed log format: '{line_str[:80]}...'")

        parsed_lines = len(records)
        invalid_lines = total_lines - parsed_lines
        return records, errors, total_lines, parsed_lines, invalid_lines
