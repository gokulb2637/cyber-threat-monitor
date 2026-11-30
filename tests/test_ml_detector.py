import os
import tempfile
from pathlib import Path
from modules.ml_detector import MLAnomalyDetector
from modules.feature_engineering import generate_synthetic_normal_dataset, extract_ip_window_features
from datetime import datetime, timezone, timedelta


def test_ml_train_save_and_load(tmp_path):
    model_file = tmp_path / "test_model.joblib"
    detector = MLAnomalyDetector(model_path=model_file, contamination=0.05)
    
    assert model_file.exists()
    assert detector.model is not None

    # Load again
    detector2 = MLAnomalyDetector(model_path=model_file)
    assert detector2.model is not None


def test_ml_normal_vs_anomaly(tmp_path):
    model_file = tmp_path / "test_model2.joblib"
    detector = MLAnomalyDetector(model_path=model_file, contamination=0.05)

    base_time = datetime(2026, 2, 24, 10, 0, 0, tzinfo=timezone.utc)

    # 1. Normal traffic (20 requests, 1 login, diverse resources)
    normal_logs = [
        {
            "timestamp": base_time + timedelta(seconds=i * 10),
            "source_ip": "192.168.1.20",
            "event_type": "LOGIN_SUCCESS" if i == 0 else "HTTP_REQUEST",
            "requested_resource": f"/page_{i % 5}",
            "status_code": 200,
        }
        for i in range(20)
    ]

    # 2. Extreme anomaly (300 requests, 150 failed logins, 150 access denied)
    anom_logs = [
        {
            "timestamp": base_time + timedelta(seconds=i),
            "source_ip": "10.99.99.99",
            "event_type": "LOGIN_FAILED" if i % 2 == 0 else "ACCESS_DENIED",
            "requested_resource": f"/exploit_probe_{i}",
            "status_code": 401 if i % 2 == 0 else 403,
        }
        for i in range(250)
    ]

    combined = normal_logs + anom_logs
    incidents = detector.analyze_logs(combined, window_minutes=5)

    # Anomaly detector should flag the extreme anomaly IP
    anom_ips = [inc["source_ip"] for inc in incidents]
    assert "10.99.99.99" in anom_ips
