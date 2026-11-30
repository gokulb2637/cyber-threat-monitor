import pandas as pd
import numpy as np
from datetime import timedelta
from collections import defaultdict


FEATURE_COLUMNS = [
    "failed_login_count",
    "success_login_count",
    "total_request_count",
    "access_denied_count",
    "distinct_resource_count",
    "request_frequency",
    "failed_login_ratio",
    "http_error_ratio",
]


def extract_ip_window_features(log_records, window_minutes=5):
    """Aggregates log events per IP over time windows into numeric feature vectors.

    Args:
        log_records: list of dict or Log model instances
        window_minutes: window size in minutes (default 5 min = 300s)

    Returns:
        tuple[pd.DataFrame, list[dict]]: (feature_df, metadata_list)
            where metadata_list contains dicts with {"source_ip", "window_start", "window_end"}
    """
    if not log_records:
        return pd.DataFrame(columns=FEATURE_COLUMNS), []

    # Convert to normalized list of dicts
    rows = []
    for log in log_records:
        t = getattr(log, "timestamp", None) or (log.get("timestamp") if isinstance(log, dict) else None)
        ip = getattr(log, "source_ip", None) or (log.get("source_ip") if isinstance(log, dict) else None)
        ev = getattr(log, "event_type", None) or (log.get("event_type") if isinstance(log, dict) else None)
        res = getattr(log, "requested_resource", None) or (log.get("requested_resource") if isinstance(log, dict) else None)
        sc = getattr(log, "status_code", None) or (log.get("status_code") if isinstance(log, dict) else None)

        if t and ip:
            rows.append({
                "timestamp": t,
                "source_ip": ip,
                "event_type": ev or "UNKNOWN",
                "resource": res or "/",
                "status_code": sc if sc is not None else 200,
            })

    if not rows:
        return pd.DataFrame(columns=FEATURE_COLUMNS), []

    df = pd.DataFrame(rows)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp")

    # Group by IP and window
    feature_rows = []
    metadata = []

    grouped = df.groupby("source_ip")
    window_delta = timedelta(minutes=window_minutes)

    for ip, ip_group in grouped:
        min_time = ip_group["timestamp"].min()
        max_time = ip_group["timestamp"].max()

        curr_window_start = min_time
        while curr_window_start <= max_time:
            curr_window_end = curr_window_start + window_delta
            win_df = ip_group[(ip_group["timestamp"] >= curr_window_start) & (ip_group["timestamp"] < curr_window_end)]

            if not win_df.empty:
                total_req = len(win_df)
                failed_logins = len(win_df[win_df["event_type"] == "LOGIN_FAILED"])
                success_logins = len(win_df[win_df["event_type"] == "LOGIN_SUCCESS"])
                access_denied = len(win_df[(win_df["event_type"] == "ACCESS_DENIED") | (win_df["status_code"].isin([401, 403]))])
                distinct_res = win_df["resource"].nunique()
                
                duration_min = max(0.1, (win_df["timestamp"].max() - win_df["timestamp"].min()).total_seconds() / 60.0)
                freq = total_req / max(1.0, duration_min)

                total_logins = failed_logins + success_logins
                failed_ratio = (failed_logins / total_logins) if total_logins > 0 else 0.0

                errors_count = len(win_df[win_df["status_code"] >= 400])
                error_ratio = (errors_count / total_req) if total_req > 0 else 0.0

                feature_rows.append({
                    "failed_login_count": float(failed_logins),
                    "success_login_count": float(success_logins),
                    "total_request_count": float(total_req),
                    "access_denied_count": float(access_denied),
                    "distinct_resource_count": float(distinct_res),
                    "request_frequency": round(float(freq), 2),
                    "failed_login_ratio": round(float(failed_ratio), 4),
                    "http_error_ratio": round(float(error_ratio), 4),
                })

                metadata.append({
                    "source_ip": ip,
                    "first_detected": win_df["timestamp"].min().to_pydatetime(),
                    "last_detected": win_df["timestamp"].max().to_pydatetime(),
                    "total_requests": total_req,
                    "failed_logins": failed_logins,
                    "distinct_resources": distinct_res,
                })

                curr_window_start = curr_window_end
            else:
                # If window was empty, jump forward to the next log timestamp in this IP group to avoid unnecessary stepping
                next_events = ip_group[ip_group["timestamp"] >= curr_window_end]
                if next_events.empty:
                    break
                curr_window_start = next_events["timestamp"].min()

    feature_df = pd.DataFrame(feature_rows, columns=FEATURE_COLUMNS)
    # Fill any potential NaNs
    feature_df = feature_df.fillna(0.0)

    return feature_df, metadata


def generate_synthetic_normal_dataset(num_samples=1500, random_seed=42):
    """Generates synthetic baseline dataset representing normal enterprise traffic for training IsolationForest."""
    rng = np.random.default_rng(random_seed)

    # Normal user patterns:
    # Most have 0 failed logins, 1-2 successful logins, 5-40 total requests, 0-1 access denied, 3-15 distinct resources
    failed_logins = rng.choice([0, 1], size=num_samples, p=[0.95, 0.05])
    success_logins = rng.choice([0, 1, 2], size=num_samples, p=[0.20, 0.70, 0.10])
    total_requests = rng.integers(5, 50, size=num_samples)
    access_denied = rng.choice([0, 1], size=num_samples, p=[0.96, 0.04])
    distinct_resources = rng.integers(2, 16, size=num_samples)
    request_frequency = total_requests / rng.uniform(1.0, 5.0, size=num_samples)

    total_logins = failed_logins + success_logins
    failed_ratio = np.where(total_logins > 0, failed_logins / np.maximum(1, total_logins), 0.0)

    error_count = access_denied + rng.choice([0, 1], size=num_samples, p=[0.92, 0.08])
    http_error_ratio = error_count / total_requests

    data = {
        "failed_login_count": failed_logins.astype(float),
        "success_login_count": success_logins.astype(float),
        "total_request_count": total_requests.astype(float),
        "access_denied_count": access_denied.astype(float),
        "distinct_resource_count": distinct_resources.astype(float),
        "request_frequency": np.round(request_frequency, 2),
        "failed_login_ratio": np.round(failed_ratio, 4),
        "http_error_ratio": np.round(http_error_ratio, 4),
    }

    df = pd.DataFrame(data, columns=FEATURE_COLUMNS)
    return df
