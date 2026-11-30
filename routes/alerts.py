from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from database.db import db
from database.models import Alert, AuditLog
from modules.alert_manager import AlertManager

alerts_bp = Blueprint("alerts", __name__)


@alerts_bp.route("/alerts")
@login_required
def alerts_view():
    page = request.args.get("page", 1, type=int)
    severity = request.args.get("severity", "").strip()
    unread_only = request.args.get("unread_only", "").strip()
    search = request.args.get("search", "").strip()

    query = Alert.query

    if severity:
        query = query.filter_by(severity=severity.upper())
    if unread_only == "1":
        query = query.filter_by(is_read=False)
    if search:
        query = query.filter(
            (Alert.title.contains(search))
            | (Alert.message.contains(search))
            | (Alert.source_ip.contains(search))
        )

    pagination = query.order_by(Alert.created_at.desc()).paginate(page=page, per_page=20, error_out=False)

    return render_template(
        "alerts.html",
        alerts=pagination.items,
        pagination=pagination,
        selected_severity=severity,
        unread_only=unread_only,
        search=search,
    )


@alerts_bp.route("/api/alerts/unread-count")
@login_required
def api_unread_count():
    count = AlertManager.get_unread_count()
    return jsonify({"unread_count": count})


@alerts_bp.route("/api/alerts/<int:alert_id>/read", methods=["POST"])
@login_required
def mark_read(alert_id):
    success = AlertManager.mark_alert_read(alert_id)
    return jsonify({"success": success})


@alerts_bp.route("/api/alerts/mark-all-read", methods=["POST"])
@login_required
def mark_all_read():
    AlertManager.mark_all_alerts_read()
    flash("All security alerts marked as read.", "success")
    return redirect(url_for("alerts.alerts_view"))
