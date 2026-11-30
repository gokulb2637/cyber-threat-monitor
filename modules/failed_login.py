from datetime import timedelta
from collections import defaultdict


class FailedLoginDetector:
    """Detects brute-force authentication attacks using a configurable sliding window."""

    def __init__(self, threshold=5, time_window_seconds=60, severity="HIGH"):
        self.threshold = int(threshold)
        self.time_window = timedelta(seconds=int(time_window_seconds))
        self.severity = severity

    def analyze(self, log_records):
        """Analyzes a list of log record dicts or Log model instances.
        
        Returns:
            list[dict]: List of detected incident dictionaries.
        """
        # Filter for failed login events
        failed_events = []
        for log in log_records:
            # Handle both dict and ORM model
            event_type = getattr(log, "event_type", None) or (log.get("event_type") if isinstance(log, dict) else None)
            if event_type == "LOGIN_FAILED":
                failed_events.append(log)

        if not failed_events:
            return []

        # Group by source IP
        events_by_ip = defaultdict(list)
        for log in failed_events:
            ip = getattr(log, "source_ip", None) or (log.get("source_ip") if isinstance(log, dict) else None)
            if ip:
                events_by_ip[ip].append(log)

        incidents = []

        for ip, logs in events_by_ip.items():
            # Sort events by timestamp
            def get_time(item):
                t = getattr(item, "timestamp", None) or (item.get("timestamp") if isinstance(item, dict) else None)
                return t

            sorted_logs = sorted(logs, key=get_time)
            
            # Sliding window check
            window_start_idx = 0
            detected_windows = []

            for i in range(len(sorted_logs)):
                curr_time = get_time(sorted_logs[i])
                
                # Advance window_start_idx so that sorted_logs[window_start_idx] is within curr_time - time_window
                while window_start_idx < i and (curr_time - get_time(sorted_logs[window_start_idx])) > self.time_window:
                    window_start_idx += 1

                window_count = i - window_start_idx + 1

                if window_count >= self.threshold:
                    first_time = get_time(sorted_logs[window_start_idx])
                    last_time = curr_time

                    # Avoid duplicate overlapping detections for this IP
                    already_covered = False
                    for (prev_start, prev_end) in detected_windows:
                        if abs((first_time - prev_start).total_seconds()) < 10 and abs((last_time - prev_end).total_seconds()) < 10:
                            already_covered = True
                            break

                    if not already_covered:
                        # Collect target usernames
                        usernames = set()
                        for item in sorted_logs[window_start_idx : i + 1]:
                            u = getattr(item, "username", None) or (item.get("username") if isinstance(item, dict) else None)
                            if u:
                                usernames.add(u)

                        targets_str = f" Target username(s): {', '.join(sorted(usernames))}." if usernames else ""
                        detected_windows.append((first_time, last_time))

                        incidents.append({
                            "source_ip": ip,
                            "incident_type": "BRUTE_FORCE",
                            "severity": self.severity,
                            "detection_method": "RULE_BASED",
                            "description": (
                                f"Possible brute-force login attack detected from {ip}. "
                                f"{window_count} failed login attempts within {int(self.time_window.total_seconds())}s "
                                f"(threshold: {self.threshold}).{targets_str}"
                            ),
                            "observed_value": str(window_count),
                            "threshold_value": str(self.threshold),
                            "first_detected": first_time,
                            "last_detected": last_time,
                        })
                        # Move start pointer forward past current window to prevent redundant alerts for same surge
                        window_start_idx = i + 1

        return incidents
