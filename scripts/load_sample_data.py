import sys
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import create_app
from database.db import db
from database.models import UploadedFile, Log, Incident, Alert, AuditLog
from database.seed import seed_database
from modules.ml_detector import MLAnomalyDetector
from modules.log_parser import LogParser
from routes.logs import run_threat_detection_pipeline


def load_samples():
    app = create_app("development")
    with app.app_context():
        print("[*] Checking database structure & seeding base rules...")
        db.create_all()
        seed_database()

        # Ensure ML model is trained and ready
        model_path = app.config.get("ML_MODEL_PATH")
        if not model_path.exists():
            print("[*] Training baseline Isolation Forest model...")
            ml_det = MLAnomalyDetector(model_path=model_path)
            ml_det.train_baseline()

        # Check if sample files are already imported to prevent redundant duplication
        existing_sample = UploadedFile.query.filter_by(original_filename="mixed_server_logs.csv").first()
        if existing_sample:
            print("[i] Sample dataset 'mixed_server_logs.csv' is already imported in database.")
            print("[+] Skipping redundant import. Database is ready!")
            return

        sample_csv_path = BASE_DIR / "sample_logs" / "mixed_server_logs.csv"
        if not sample_csv_path.exists():
            from scripts.generate_sample_logs import generate_all
            generate_all()

        print(f"[*] Importing sample data from {sample_csv_path}...")
        with open(sample_csv_path, "r", encoding="utf-8") as f:
            content_str = f.read()

        records, errors, total, parsed, invalid = LogParser.parse_file_content(content_str, filename="mixed_server_logs.csv")
        print(f"[*] Parsed {parsed} records out of {total} lines ({invalid} invalid).")

        file_size = len(content_str.encode("utf-8"))
        uploaded_file = UploadedFile(
            filename="sample_mixed_server_logs.csv",
            original_filename="mixed_server_logs.csv",
            file_path=str(sample_csv_path),
            uploaded_by="System Seed",
            file_size=file_size,
            processing_status="PROCESSING",
            total_lines=total,
            parsed_lines=parsed,
            invalid_lines=invalid,
        )
        db.session.add(uploaded_file)
        db.session.flush()

        for r in records:
            log_obj = Log(
                uploaded_file_id=uploaded_file.id,
                timestamp=r["timestamp"],
                source_ip=r["source_ip"],
                username=r["username"],
                http_method=r["http_method"],
                requested_resource=r["requested_resource"],
                status_code=r["status_code"],
                event_type=r["event_type"],
                event_category=r["event_category"],
                user_agent=r["user_agent"],
                raw_message=r["raw_message"],
            )
            db.session.add(log_obj)

        db.session.commit()

        # Run threat detection pipeline
        print("[*] Running rule-based and ML anomaly detection pipeline across sample records...")
        incidents_count = run_threat_detection_pipeline(records, user_name="System Seed")
        uploaded_file.processing_status = "COMPLETED"

        audit = AuditLog(
            username="System Seed",
            action="SAMPLE_DATA_LOADED",
            entity_type="UploadedFile",
            entity_id=uploaded_file.id,
            details=f"Loaded 300+ simulated events. Generated {incidents_count} security incidents.",
        )
        db.session.add(audit)
        db.session.commit()

        print(f"[+] Sample data load complete: {parsed} logs inserted, {incidents_count} incidents generated.")


if __name__ == "__main__":
    load_samples()
