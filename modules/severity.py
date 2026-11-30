SEVERITY_LEVELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "NORMAL"]

SEVERITY_WEIGHTS = {
    "CRITICAL": 4,
    "HIGH": 3,
    "MEDIUM": 2,
    "LOW": 1,
    "NORMAL": 0,
}

SEVERITY_COLORS = {
    "CRITICAL": {
        "hex": "#dc3545",       # Bright Red
        "badge": "badge-critical",
        "label": "Critical",
        "bootstrap": "danger",
    },
    "HIGH": {
        "hex": "#fd7e14",       # Orange
        "badge": "badge-high",
        "label": "High",
        "bootstrap": "warning",
    },
    "MEDIUM": {
        "hex": "#ffc107",       # Yellow
        "badge": "badge-medium",
        "label": "Medium",
        "bootstrap": "warning",
    },
    "LOW": {
        "hex": "#0dcaf0",       # Light Blue
        "badge": "badge-low",
        "label": "Low",
        "bootstrap": "info",
    },
    "NORMAL": {
        "hex": "#198754",       # Green
        "badge": "badge-normal",
        "label": "Normal",
        "bootstrap": "success",
    },
}


class SeverityClassifier:
    """Centralized severity evaluation engine."""

    @staticmethod
    def get_color(severity):
        """Returns visual styling metadata for a given severity string."""
        sev = (severity or "LOW").upper()
        return SEVERITY_COLORS.get(sev, SEVERITY_COLORS["LOW"])

    @staticmethod
    def get_weight(severity):
        """Returns integer weight for sorting or prioritization."""
        sev = (severity or "NORMAL").upper()
        return SEVERITY_WEIGHTS.get(sev, 0)

    @staticmethod
    def evaluate_combined_threats(incidents_list):
        """Evaluates whether multiple related incidents for the same IP elevate severity to CRITICAL.
        
        Example: If an IP has BOTH a BRUTE_FORCE detection and a BLACKLISTED_IP detection,
        or both EXCESSIVE_REQUESTS and REPEATED_ACCESS_DENIED, escalate to CRITICAL.
        """
        # Group incident types by source IP
        ip_types = {}
        for inc in incidents_list:
            ip = inc.get("source_ip")
            itype = inc.get("incident_type")
            if ip and itype:
                ip_types.setdefault(ip, set()).add(itype)

        escalated_incidents = []
        for inc in incidents_list:
            updated = dict(inc)
            ip = updated.get("source_ip")
            current_sev = updated.get("severity", "LOW")

            # Check escalation criteria
            types_for_ip = ip_types.get(ip, set())
            if len(types_for_ip) >= 2:
                # Compound attack: e.g. BRUTE_FORCE + BLACKLISTED_IP or EXCESSIVE_REQUESTS + REPEATED_ACCESS_DENIED
                if (
                    ("BRUTE_FORCE" in types_for_ip and "BLACKLISTED_IP" in types_for_ip)
                    or ("EXCESSIVE_REQUESTS" in types_for_ip and "REPEATED_ACCESS_DENIED" in types_for_ip)
                    or ("BRUTE_FORCE" in types_for_ip and "EXCESSIVE_REQUESTS" in types_for_ip)
                ):
                    updated["severity"] = "CRITICAL"
                    updated["description"] += " [ESCALATED TO CRITICAL: Multiple correlated attack vectors detected]"

            escalated_incidents.append(updated)

        return escalated_incidents
