import os
import uuid
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from flask_login import current_user

from database.db import db
from database.models import UploadedFile, Log, Incident, BlockedIP, DetectionRule, AuditLog
from modules.log_parser import LogParser
from modules.failed_login import FailedLoginDetector
from modules.ip_analyzer import IPAnalyzer
from modules.access_analyzer import UnusualAccessAnalyzer
from modules.ml_detector import MLAnomalyDetector
from modules.alert_manager import AlertManager

logs_bp = Blueprint("logs", __name__)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in {"log", "txt", "csv"}


def run_threat_detection_pipeline(parsed_records, user_name="Admin"):
    """Runs all rule-based and ML detectors on the newly parsed log records."""
    all_detections = []

    # 1. Load detection rules
    rules = {r.rule_type: r for r in DetectionRule.query.all()}

    # 2. Failed Login Detector (Brute Force)
    fl_rule = rules.get("FAILED_LOGIN")
    if fl_rule and fl_rule.is_enabled:
        fl_detector = FailedLoginDetector(
            threshold=fl_rule.threshold,
            time_window_seconds=fl_rule.time_window,
            severity=fl_rule.severity,
        )
        all_detections.extend(fl_detector.analyze(parsed_records))

    # 3. IP Analyzer (Blacklist)
    ip_rule = rules.get("SUSPICIOUS_IP")
    if ip_rule and ip_rule.is_enabled:
        blocked_records = BlockedIP.query.all()
        blocked_map = {b.ip_address: b.reason for b in blocked_records}
        ip_analyzer = IPAnalyzer(blocked_ip_map=blocked_map, severity=ip_rule.severity)
        all_detections.extend(ip_analyzer.analyze(parsed_records))

    # 4. Unusual Access Analyzer (Rate, 401/403, Off-Hours, Resource Scan)
    access_rules_cfg = {}
    for r_type in ["EXCESSIVE_REQUESTS", "REPEATED_ACCESS_DENIED", "UNUSUAL_ACCESS_TIME", "EXCESSIVE_RESOURCES"]:
        r = rules.get(r_type)
        if r:
            access_rules_cfg[r_type] = {
                "threshold": r.threshold,
                "time_window": r.time_window,
                "severity": r.severity,
                "is_enabled": r.is_enabled,
                "start_hour": 8,
                "end_hour": 18,
            }
    access_analyzer = UnusualAccessAnalyzer(access_rules_cfg)
    all_detections.extend(access_analyzer.analyze(parsed_records))

    # 5. Machine Learning Isolation Forest Anomaly Detection
    ml_rule = rules.get("ML_ANOMALY")
    if ml_rule and ml_rule.is_enabled:
        try:
            model_path = current_app.config.get("ML_MODEL_PATH")
            ml_detector = MLAnomalyDetector(model_path=model_path)
            ml_anomalies = ml_detector.analyze_logs(parsed_records, severity=ml_rule.severity)
            all_detections.extend(ml_anomalies)
        except Exception as e:
            print(f"[ML Pipeline] Warning during ML detection: {e}")

    # 6. Process all detections into Incidents and Alerts
    created_incidents = AlertManager.process_detections(all_detections, username=user_name)
    return len(created_incidents)


@logs_bp.route("/upload", methods=["GET", "POST"])
def upload_view():
    if request.method == "POST":
        if "log_file" not in request.files:
            flash("No file part in the upload request.", "danger")
            return redirect(request.url)

        file = request.files["log_file"]
        if file.filename == "":
            flash("No file selected.", "danger")
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash("Invalid file format. Only .log, .txt, and .csv files are permitted.", "danger")
            return redirect(request.url)

        # Sanitize filename and save securely
        orig_filename = secure_filename(file.filename)
        unique_name = f"{uuid.uuid4().hex[:10]}_{orig_filename}"
        upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
        upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = upload_dir / unique_name

        try:
            content_bytes = file.read()
            file_size = len(content_bytes)

            with open(file_path, "wb") as f:
                f.write(content_bytes)

            content_str = content_bytes.decode("utf-8", errors="replace")

            # Parse content
            records, errors, total, parsed, invalid = LogParser.parse_file_content(content_str, filename=orig_filename)

            uname = getattr(current_user, 'username', 'admin') or 'admin'
            uid = getattr(current_user, 'id', 1) or 1

            # Record file in DB
            uploaded_file = UploadedFile(
                filename=unique_name,
                original_filename=orig_filename,
                file_path=str(file_path),
                uploaded_by=uname,
                file_size=file_size,
                processing_status="PROCESSING",
                total_lines=total,
                parsed_lines=parsed,
                invalid_lines=invalid,
            )
            db.session.add(uploaded_file)
            db.session.flush()

            # Insert parsed logs into database
            log_models = []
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
                log_models.append(log_obj)

            db.session.commit()

            # Run Threat Detection Pipeline on the parsed records
            incidents_count = run_threat_detection_pipeline(records, user_name=uname)

            uploaded_file.processing_status = "COMPLETED"

            # Audit Log
            audit = AuditLog(
                user_id=uid,
                username=uname,
                action="LOG_FILE_UPLOADED",
                entity_type="UploadedFile",
                entity_id=uploaded_file.id,
                details=f"Uploaded '{orig_filename}' ({file_size} bytes). Parsed {parsed}/{total} entries. Generated {incidents_count} incidents.",
            )
            db.session.add(audit)
            db.session.commit()

            flash(
                f"Successfully processed '{orig_filename}': {parsed} logs parsed, {invalid} invalid lines, "
                f"{incidents_count} security incidents identified.",
                "success",
            )
            return redirect(url_for("logs.logs_view"))

        except Exception as e:
            db.session.rollback()
            flash(f"Error parsing log file: {str(e)}", "danger")
            return redirect(url_for("logs.upload_view"))

    uploaded_files = UploadedFile.query.order_by(UploadedFile.upload_time.desc()).limit(15).all()
    return render_template("upload.html", uploaded_files=uploaded_files)


@logs_bp.route("/logs")
def logs_view():
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "").strip()
    event_type = request.args.get("event_type", "").strip()
    source_ip = request.args.get("ip", "").strip()

    query = Log.query

    if search:
        query = query.filter(
            (Log.source_ip.contains(search))
            | (Log.requested_resource.contains(search))
            | (Log.raw_message.contains(search))
            | (Log.username.contains(search))
        )
    if event_type:
        query = query.filter_by(event_type=event_type)
    if source_ip:
        query = query.filter_by(source_ip=source_ip)

    pagination = query.order_by(Log.timestamp.desc()).paginate(page=page, per_page=25, error_out=False)
    
    # Get distinct event types for filter dropdown
    distinct_types = [t[0] for t in db.session.query(Log.event_type).distinct().all()]

    return render_template(
        "logs.html",
        logs=pagination.items,
        pagination=pagination,
        search=search,
        selected_event_type=event_type,
        selected_ip=source_ip,
        distinct_types=distinct_types,
    )


@logs_bp.route("/api/logs")
def api_logs():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()

    query = Log.query
    if search:
        query = query.filter(
            (Log.source_ip.contains(search)) | (Log.requested_resource.contains(search)) | (Log.raw_message.contains(search))
        )

    pagination = query.order_by(Log.timestamp.desc()).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "items": [log.to_dict() for log in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "page": pagination.page,
    })


@logs_bp.route("/logs/delete-file/<int:file_id>", methods=["POST"])
def delete_file(file_id):
    file_record = db.get_or_404(UploadedFile, file_id)
    filename = file_record.original_filename

    # Delete physical file if exists
    try:
        p = Path(file_record.file_path)
        if p.exists():
            p.unlink()
    except Exception as e:
        print(f"Warning deleting file from disk: {e}")

    # Remove from DB (cascade deletes logs)
    db.session.delete(file_record)

    uid = getattr(current_user, 'id', 1) or 1
    uname = getattr(current_user, 'username', 'admin') or 'admin'

    audit = AuditLog(
        user_id=uid,
        username=uname,
        action="LOG_FILE_DELETED",
        entity_type="UploadedFile",
        entity_id=file_id,
        details=f"Deleted file '{filename}' and all associated log records.",
    )
    db.session.add(audit)
    db.session.commit()

    flash(f"Uploaded file '{filename}' and all associated log entries have been removed.", "info")
    return redirect(url_for("logs.upload_view"))
