import uuid
from datetime import datetime, timezone
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, current_app
from flask_login import current_user

from database.db import db
from database.models import ReportHistory, AuditLog
from modules.report_generator import ReportGenerator

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports")
def reports_view():
    history = ReportHistory.query.order_by(ReportHistory.generated_at.desc()).all()
    return render_template("reports.html", report_history=history)


@reports_bp.route("/reports/generate", methods=["POST"])
def generate_report():
    report_type = request.form.get("report_type", "PDF").upper()
    start_date_str = request.form.get("start_date", "").strip()
    end_date_str = request.form.get("end_date", "").strip()

    start_date = None
    end_date = None

    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            pass

    if end_date_str:
        try:
            # End of day 23:59:59
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
        except ValueError:
            pass

    metrics = ReportGenerator.gather_report_metrics(start_date=start_date, end_date=end_date)

    report_dir = Path(current_app.config["REPORT_FOLDER"])
    report_dir.mkdir(parents=True, exist_ok=True)

    timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    rand_suffix = uuid.uuid4().hex[:6]

    if report_type == "CSV":
        filename = f"security_report_{timestamp_str}_{rand_suffix}.csv"
        file_path = report_dir / filename
        ReportGenerator.generate_csv(metrics, output_path=file_path)
    else:
        report_type = "PDF"
        filename = f"security_report_{timestamp_str}_{rand_suffix}.pdf"
        file_path = report_dir / filename
        ReportGenerator.generate_pdf(metrics, output_path=str(file_path))

    uname = getattr(current_user, 'username', 'admin') or 'admin'
    uid = getattr(current_user, 'id', 1) or 1

    # Save to ReportHistory
    report_record = ReportHistory(
        report_name=filename,
        report_type=report_type,
        file_path=str(file_path),
        start_date=start_date,
        end_date=end_date,
        total_logs=metrics["total_logs"],
        total_incidents=metrics["total_incidents"],
        generated_by=uname,
    )
    db.session.add(report_record)

    audit = AuditLog(
        user_id=uid,
        username=uname,
        action="REPORT_GENERATED",
        entity_type="ReportHistory",
        entity_id=report_record.id,
        details=f"Generated {report_type} security report '{filename}' covering {metrics['total_logs']} logs and {metrics['total_incidents']} incidents.",
    )
    db.session.add(audit)
    db.session.commit()

    flash(f"Report '{filename}' generated successfully ({report_type}).", "success")
    return redirect(url_for("reports.reports_view"))


@reports_bp.route("/reports/download/<int:report_id>")
def download_report(report_id):
    record = db.get_or_404(ReportHistory, report_id)
    file_path = Path(record.file_path).resolve()
    report_dir = Path(current_app.config["REPORT_FOLDER"]).resolve()

    # Path traversal protection
    try:
        file_path.relative_to(report_dir)
        is_safe = file_path.exists() and file_path.is_file()
    except ValueError:
        is_safe = False

    if not is_safe:
        flash("Requested report file does not exist on server.", "danger")
        return redirect(url_for("reports.reports_view"))

    mimetype = "application/pdf" if record.report_type == "PDF" else "text/csv"
    return send_file(
        str(file_path),
        mimetype=mimetype,
        as_attachment=True,
        download_name=record.report_name,
    )
