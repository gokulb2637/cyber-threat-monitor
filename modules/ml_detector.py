import os
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from modules.feature_engineering import (
    FEATURE_COLUMNS,
    extract_ip_window_features,
    generate_synthetic_normal_dataset,
)


class MLAnomalyDetector:
    """Scikit-learn Isolation Forest Anomaly Detector for log activity patterns."""

    def __init__(self, model_path=None, contamination=0.05, random_state=42):
        self.model_path = Path(model_path) if model_path else Path("ml_models/isolation_forest.joblib")
        self.contamination = float(contamination)
        self.random_state = int(random_state)
        self.model = None
        self._load_or_train()

    def _load_or_train(self):
        """Loads the trained model from disk, or automatically trains baseline if missing."""
        if self.model_path.exists():
            try:
                self.model = joblib.load(self.model_path)
                return
            except Exception as e:
                print(f"[MLAnomalyDetector] Warning: Failed to load model from {self.model_path}: {e}")

        # Fallback: Train initial baseline model
        self.train_baseline()

    def train_baseline(self, num_samples=2000):
        """Trains Isolation Forest on synthetic normal activity dataset and saves to disk."""
        df_normal = generate_synthetic_normal_dataset(num_samples=num_samples, random_seed=self.random_state)
        self.model = IsolationForest(
            n_estimators=100,
            contamination=self.contamination,
            random_state=self.random_state,
            n_jobs=-1,
        )
        self.model.fit(df_normal[FEATURE_COLUMNS])

        # Ensure directory exists before saving
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, self.model_path)
        return self.model

    def predict_features(self, feature_df, metadata_list, severity="MEDIUM"):
        """Given a feature DataFrame and metadata, predicts anomalies.

        Returns:
            list[dict]: List of ML anomaly incident records.
        """
        if self.model is None:
            self._load_or_train()

        if feature_df.empty or len(metadata_list) == 0:
            return []

        # Ensure correct column ordering and handle missing
        X = feature_df[FEATURE_COLUMNS].fillna(0.0)

        # Scikit-learn IsolationForest outputs: 1 for normal, -1 for anomaly
        preds = self.model.predict(X)
        scores = self.model.decision_function(X)  # Lower is more abnormal

        anomalies = []
        for idx, (pred, score) in enumerate(zip(preds, scores)):
            if pred == -1:  # Anomaly detected
                meta = metadata_list[idx]
                row = X.iloc[idx]

                ip = meta.get("source_ip", "Unknown")
                first_time = meta.get("first_detected")
                last_time = meta.get("last_detected")

                feat_summary = (
                    f"Requests: {int(row['total_request_count'])}, "
                    f"Failed Logins: {int(row['failed_login_count'])}, "
                    f"Access Denied: {int(row['access_denied_count'])}, "
                    f"Distinct URIs: {int(row['distinct_resource_count'])}, "
                    f"Frequency: {row['request_frequency']}/min"
                )

                description = (
                    f"Machine learning anomaly detected from {ip} via Isolation Forest. "
                    f"Anomaly score: {score:.3f}. Observed pattern: [{feat_summary}]."
                )

                anomalies.append({
                    "source_ip": ip,
                    "incident_type": "ML_ANOMALY",
                    "severity": severity,
                    "detection_method": "MACHINE_LEARNING",
                    "description": description,
                    "observed_value": f"Anomaly Score: {score:.3f}",
                    "threshold_value": f"Contamination: {self.contamination}",
                    "first_detected": first_time,
                    "last_detected": last_time,
                })

        return anomalies

    def analyze_logs(self, log_records, window_minutes=5, severity="MEDIUM"):
        """Convenience method: takes raw logs, extracts features, runs prediction."""
        feature_df, metadata = extract_ip_window_features(log_records, window_minutes=window_minutes)
        if feature_df.empty:
            return []
        return self.predict_features(feature_df, metadata, severity=severity)
