from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user
from sqlalchemy import func
from database.db import db
from database.models import Log, Incident, Alert, BlockedIP, AuditLog

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def dashboard_view():
    recent_incidents = Incident.query.order_by(Incident.last_detected.desc()).limit(8).all()
    recent_activities = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(6).all()
    return render_template(
        "dashboard.html",
        recent_incidents=recent_incidents,
        recent_activities=recent_activities,
    )


@dashboard_bp.route("/api/statistics")
@login_required
def api_statistics():
    """Returns actual counts for the six dashboard metric cards."""
    total_logs = Log.query.count()
    total_incidents = Incident.query.count()
    critical_alerts = Alert.query.filter_by(severity="CRITICAL").count()
    high_alerts = Alert.query.filter_by(severity="HIGH").count()
    
    # Suspicious IPs: distinct IPs involved in incidents or configured in blocked list
    incident_ips = db.session.query(Incident.source_ip).distinct().count()
    blocked_ips = BlockedIP.query.count()
    suspicious_ips = max(incident_ips, blocked_ips)

    failed_logins = Log.query.filter(Log.event_type == "LOGIN_FAILED").count()

    return jsonify({
        "total_logs": total_logs,
        "total_incidents": total_incidents,
        "critical_alerts": critical_alerts,
        "high_alerts": high_alerts,
        "suspicious_ips": suspicious_ips,
        "failed_logins": failed_logins,
    })


@dashboard_bp.route("/api/event-trends")
@login_required
def api_event_trends():
    """Returns time-series event counts. Supports ?interval=hourly or ?interval=daily."""
    interval = request.args.get("interval", "hourly").lower()
    
    # Fetch recent logs (last 7 days or all if less)
    logs = Log.query.order_by(Log.timestamp.asc()).all()
    if not logs:
        return jsonify({"labels": [], "counts": []})

    trend_counts = {}
    for log in logs:
        dt = log.timestamp
        if interval == "daily":
            key = dt.strftime("%Y-%m-%d")
        else:
            key = dt.strftime("%m-%d %H:00")
        trend_counts[key] = trend_counts.get(key, 0) + 1

    # Keep at most last 24 intervals if hourly, or 14 if daily
    max_pts = 24 if interval == "hourly" else 14
    keys = list(trend_counts.keys())[-max_pts:]
    counts = [trend_counts[k] for k in keys]

    return jsonify({
        "labels": keys,
        "counts": counts,
    })


@dashboard_bp.route("/api/severity-distribution")
@login_required
def api_severity_distribution():
    """Returns counts for Incident Severity distribution (Critical, High, Medium, Low)."""
    crit = Incident.query.filter_by(severity="CRITICAL").count()
    high = Incident.query.filter_by(severity="HIGH").count()
    med = Incident.query.filter_by(severity="MEDIUM").count()
    low = Incident.query.filter_by(severity="LOW").count()

    return jsonify({
        "labels": ["Critical", "High", "Medium", "Low"],
        "counts": [crit, high, med, low],
        "colors": ["#dc3545", "#fd7e14", "#ffc107", "#0dcaf0"],
    })


@dashboard_bp.route("/api/event-categories")
@login_required
def api_event_categories():
    """Returns incident counts grouped by detection category."""
    cats = {
        "Failed Login / Brute Force": Incident.query.filter_by(incident_type="BRUTE_FORCE").count(),
        "Suspicious IP Activity": Incident.query.filter_by(incident_type="BLACKLISTED_IP").count(),
        "Unauthorized Access": Incident.query.filter_by(incident_type="REPEATED_ACCESS_DENIED").count(),
        "Unusual Access / DoS": (
            Incident.query.filter(Incident.incident_type.in_(["EXCESSIVE_REQUESTS", "EXCESSIVE_RESOURCES", "UNUSUAL_ACCESS_TIME"])).count()
        ),
        "ML Anomalies": Incident.query.filter_by(incident_type="ML_ANOMALY").count(),
    }

    return jsonify({
        "labels": list(cats.keys()),
        "counts": list(cats.values()),
    })


@dashboard_bp.route("/api/login-activity")
@login_required
def api_login_activity():
    """Returns successful vs failed login counts."""
    success = Log.query.filter_by(event_type="LOGIN_SUCCESS").count()
    failed = Log.query.filter_by(event_type="LOGIN_FAILED").count()

    return jsonify({
        "labels": ["Successful Logins", "Failed Logins"],
        "counts": [success, failed],
        "colors": ["#198754", "#dc3545"],
    })


@dashboard_bp.route("/api/recent-activities")
@login_required
def api_recent_activities():
    """Returns actual activity feed items."""
    audits = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10).all()
    return jsonify([a.to_dict() for a in audits])
