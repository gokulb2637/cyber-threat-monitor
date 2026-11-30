from datetime import timedelta
from collections import defaultdict


class UnusualAccessAnalyzer:
    """Analyzes log streams for abnormal traffic rates, repeated 401/403s, out-of-hours activity, and resource scanning."""

    def __init__(self, rules_config=None):
        """Args:
            rules_config: dict containing parameters for each rule type:
                - EXCESSIVE_REQUESTS: {threshold, time_window, severity, is_enabled}
                - REPEATED_ACCESS_DENIED: {threshold, time_window, severity, is_enabled}
                - UNUSUAL_ACCESS_TIME: {start_hour, end_hour, severity, is_enabled}
                - EXCESSIVE_RESOURCES: {threshold, time_window, severity, is_enabled}
        """
        self.rules = rules_config or {}

    def _get_rule_cfg(self, rule_type, default_thresh, default_window, default_sev, default_enabled=True):
        cfg = self.rules.get(rule_type, {})
        threshold = cfg.get("threshold", default_thresh)
        time_window = cfg.get("time_window", default_window)
        severity = cfg.get("severity", default_sev)
        is_enabled = cfg.get("is_enabled", default_enabled)
        return float(threshold), int(time_window), severity, bool(is_enabled)

    def analyze(self, log_records):
        """Executes all enabled access rules against log records.
        
        Returns:
            list[dict]: List of detected incidents.
        """
        if not log_records:
            return []

        incidents = []

        # 1. Rule: Excessive Requests
        thresh_req, win_req, sev_req, en_req = self._get_rule_cfg("EXCESSIVE_REQUESTS", 100, 60, "HIGH", True)
        if en_req:
            incidents.extend(self._detect_excessive_requests(log_records, thresh_req, win_req, sev_req))

        # 2. Rule: Repeated Unauthorized Access (401/403)
        thresh_denied, win_denied, sev_denied, en_denied = self._get_rule_cfg("REPEATED_ACCESS_DENIED", 5, 120, "MEDIUM", True)
        if en_denied:
            incidents.extend(self._detect_repeated_denied(log_records, thresh_denied, win_denied, sev_denied))

        # 3. Rule: Unusual Access Time
        cfg_time = self.rules.get("UNUSUAL_ACCESS_TIME", {})
        en_time = cfg_time.get("is_enabled", False)
        if en_time:
            start_hour = int(cfg_time.get("start_hour", 8))
            end_hour = int(cfg_time.get("end_hour", 18))
            sev_time = cfg_time.get("severity", "LOW")
            incidents.extend(self._detect_unusual_time(log_records, start_hour, end_hour, sev_time))

        # 4. Rule: Excessive Distinct Resource Access (Scanning)
        thresh_res, win_res, sev_res, en_res = self._get_rule_cfg("EXCESSIVE_RESOURCES", 20, 60, "MEDIUM", True)
        if en_res:
            incidents.extend(self._detect_excessive_resources(log_records, thresh_res, win_res, sev_res))

        return incidents

    def _get_time(self, item):
        t = getattr(item, "timestamp", None) or (item.get("timestamp") if isinstance(item, dict) else None)
        return t

    def _get_ip(self, item):
        return getattr(item, "source_ip", None) or (item.get("source_ip") if isinstance(item, dict) else None)

    def _get_resource(self, item):
        return getattr(item, "requested_resource", None) or (item.get("requested_resource") if isinstance(item, dict) else None)

    def _get_event_type(self, item):
        return getattr(item, "event_type", None) or (item.get("event_type") if isinstance(item, dict) else None)

    def _detect_excessive_requests(self, logs, threshold, window_seconds, severity):
        """Flags IPs that exceed the threshold number of requests in window_seconds."""
        events_by_ip = defaultdict(list)
        for log in logs:
            ip = self._get_ip(log)
            if ip:
                events_by_ip[ip].append(log)

        window_td = timedelta(seconds=window_seconds)
        incidents = []

        for ip, ip_logs in events_by_ip.items():
            sorted_logs = sorted(ip_logs, key=self._get_time)
            window_start_idx = 0

            for i in range(len(sorted_logs)):
                curr_time = self._get_time(sorted_logs[i])
                while window_start_idx < i and (curr_time - self._get_time(sorted_logs[window_start_idx])) > window_td:
                    window_start_idx += 1

                count = i - window_start_idx + 1
                if count >= threshold:
                    first_time = self._get_time(sorted_logs[window_start_idx])
                    incidents.append({
                        "source_ip": ip,
                        "incident_type": "EXCESSIVE_REQUESTS",
                        "severity": severity,
                        "detection_method": "RULE_BASED",
                        "description": (
                            f"Excessive request rate from {ip}: {count} requests within {window_seconds}s "
                            f"(threshold: {int(threshold)})."
                        ),
                        "observed_value": f"{count} requests",
                        "threshold_value": f"{int(threshold)} / {window_seconds}s",
                        "first_detected": first_time,
                        "last_detected": curr_time,
                    })
                    # Skip past this window
                    window_start_idx = i + 1

        return incidents

    def _detect_repeated_denied(self, logs, threshold, window_seconds, severity):
        """Flags IPs generating repeated ACCESS_DENIED or 401/403 events."""
        events_by_ip = defaultdict(list)
        for log in logs:
            ev = self._get_event_type(log)
            sc = getattr(log, "status_code", None) or (log.get("status_code") if isinstance(log, dict) else None)
            if ev == "ACCESS_DENIED" or sc in (401, 403):
                ip = self._get_ip(log)
                if ip:
                    events_by_ip[ip].append(log)

        window_td = timedelta(seconds=window_seconds)
        incidents = []

        for ip, ip_logs in events_by_ip.items():
            sorted_logs = sorted(ip_logs, key=self._get_time)
            window_start_idx = 0

            for i in range(len(sorted_logs)):
                curr_time = self._get_time(sorted_logs[i])
                while window_start_idx < i and (curr_time - self._get_time(sorted_logs[window_start_idx])) > window_td:
                    window_start_idx += 1

                count = i - window_start_idx + 1
                if count >= threshold:
                    first_time = self._get_time(sorted_logs[window_start_idx])
                    incidents.append({
                        "source_ip": ip,
                        "incident_type": "REPEATED_ACCESS_DENIED",
                        "severity": severity,
                        "detection_method": "RULE_BASED",
                        "description": (
                            f"Repeated unauthorized access (401/403 / ACCESS_DENIED) from {ip}: "
                            f"{count} denied requests in {window_seconds}s (threshold: {int(threshold)})."
                        ),
                        "observed_value": f"{count} denied requests",
                        "threshold_value": f"{int(threshold)} / {window_seconds}s",
                        "first_detected": first_time,
                        "last_detected": curr_time,
                    })
                    window_start_idx = i + 1

        return incidents

    def _detect_unusual_time(self, logs, start_hour, end_hour, severity):
        """Flags requests occurring outside normal operating hours (e.g. 08:00 - 18:00 UTC)."""
        off_hours_by_ip = defaultdict(list)
        for log in logs:
            t = self._get_time(log)
            if t:
                hour = t.hour
                if hour < start_hour or hour >= end_hour:
                    ip = self._get_ip(log)
                    if ip:
                        off_hours_by_ip[ip].append(log)

        incidents = []
        for ip, ip_logs in off_hours_by_ip.items():
            sorted_logs = sorted(ip_logs, key=self._get_time)
            first_time = self._get_time(sorted_logs[0])
            last_time = self._get_time(sorted_logs[-1])
            count = len(sorted_logs)

            incidents.append({
                "source_ip": ip,
                "incident_type": "UNUSUAL_ACCESS_TIME",
                "severity": severity,
                "detection_method": "RULE_BASED",
                "description": (
                    f"Activity observed outside standard operating hours ({start_hour:02d}:00 - {end_hour:02d}:00 UTC) "
                    f"from {ip}. Total off-hours requests: {count}."
                ),
                "observed_value": f"{count} requests off-hours",
                "threshold_value": f"{start_hour:02d}:00-{end_hour:02d}:00 UTC",
                "first_detected": first_time,
                "last_detected": last_time,
            })

        return incidents

    def _detect_excessive_resources(self, logs, threshold, window_seconds, severity):
        """Flags IPs that access an unusually high number of distinct resources/endpoints (Directory traversal/enumeration)."""
        events_by_ip = defaultdict(list)
        for log in logs:
            ip = self._get_ip(log)
            res = self._get_resource(log)
            if ip and res:
                events_by_ip[ip].append(log)

        window_td = timedelta(seconds=window_seconds)
        incidents = []

        for ip, ip_logs in events_by_ip.items():
            sorted_logs = sorted(ip_logs, key=self._get_time)
            window_start_idx = 0

            for i in range(len(sorted_logs)):
                curr_time = self._get_time(sorted_logs[i])
                while window_start_idx < i and (curr_time - self._get_time(sorted_logs[window_start_idx])) > window_td:
                    window_start_idx += 1

                # Count distinct resources in window
                distinct_resources = {self._get_resource(l) for l in sorted_logs[window_start_idx : i + 1] if self._get_resource(l)}
                distinct_count = len(distinct_resources)

                if distinct_count >= threshold:
                    first_time = self._get_time(sorted_logs[window_start_idx])
                    sample_resources = list(distinct_resources)[:5]
                    incidents.append({
                        "source_ip": ip,
                        "incident_type": "EXCESSIVE_RESOURCES",
                        "severity": severity,
                        "detection_method": "RULE_BASED",
                        "description": (
                            f"High distinct resource enumeration from {ip}: "
                            f"{distinct_count} unique endpoints probed in {window_seconds}s "
                            f"(threshold: {int(threshold)}). Samples: {', '.join(sample_resources)}"
                        ),
                        "observed_value": f"{distinct_count} distinct URIs",
                        "threshold_value": f"{int(threshold)} unique / {window_seconds}s",
                        "first_detected": first_time,
                        "last_detected": curr_time,
                    })
                    window_start_idx = i + 1

        return incidents
