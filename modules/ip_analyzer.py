import ipaddress
from datetime import datetime, timezone
from collections import defaultdict


def validate_ip_string(ip_str):
    """Validates an IP string using Python's ipaddress module.
    
    Returns:
        tuple[bool, str]: (is_valid, normalized_ip_or_error_msg)
    """
    if not ip_str or not isinstance(ip_str, str):
        return False, "IP address cannot be empty."

    cleaned = ip_str.strip()
    try:
        ip_obj = ipaddress.ip_address(cleaned)
        return True, str(ip_obj)
    except ValueError:
        return False, f"Invalid IP address format: '{cleaned}'"


class IPAnalyzer:
    """Analyzes log traffic against an administrator-configured IP blacklist."""

    def __init__(self, blocked_ip_map=None, severity="HIGH"):
        """Args:
            blocked_ip_map: dict of {ip_address: reason}
            severity: default incident severity for blacklisted IP activity
        """
        self.blocked_ip_map = blocked_ip_map or {}
        self.severity = severity

    def analyze(self, log_records):
        """Checks log records for any source IPs present in the blacklist.
        
        Returns:
            list[dict]: List of incident dictionaries.
        """
        if not self.blocked_ip_map or not log_records:
            return []

        matched_by_ip = defaultdict(list)

        for log in log_records:
            ip = getattr(log, "source_ip", None) or (log.get("source_ip") if isinstance(log, dict) else None)
            if ip and ip in self.blocked_ip_map:
                matched_by_ip[ip].append(log)

        incidents = []

        for ip, logs in matched_by_ip.items():
            reason = self.blocked_ip_map.get(ip, "Administrator blacklisted IP")
            count = len(logs)

            def get_time(item):
                t = getattr(item, "timestamp", None) or (item.get("timestamp") if isinstance(item, dict) else None)
                return t

            sorted_logs = sorted(logs, key=get_time)
            first_time = get_time(sorted_logs[0])
            last_time = get_time(sorted_logs[-1])

            incidents.append({
                "source_ip": ip,
                "incident_type": "BLACKLISTED_IP",
                "severity": self.severity,
                "detection_method": "RULE_BASED",
                "description": (
                    f"Activity detected from blacklisted IP address {ip}. "
                    f"Configured reason: '{reason}'. "
                    f"Total matching requests: {count}."
                ),
                "observed_value": f"{count} requests",
                "threshold_value": "1 match (Blacklist)",
                "first_detected": first_time,
                "last_detected": last_time,
            })

        return incidents
