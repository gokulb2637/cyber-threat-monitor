import sys
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from modules.ml_detector import MLAnomalyDetector


def train():
    model_path = BASE_DIR / "ml_models" / "isolation_forest.joblib"
    print(f"[*] Training Scikit-learn Isolation Forest Anomaly Detection model...")
    print(f"[*] Target model path: {model_path}")
    detector = MLAnomalyDetector(model_path=model_path, contamination=0.05, random_state=42)
    detector.train_baseline(num_samples=2500)
    print(f"[+] Model successfully trained and serialized with joblib to {model_path}.")


if __name__ == "__main__":
    train()
