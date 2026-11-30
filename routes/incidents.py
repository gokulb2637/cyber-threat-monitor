from datetime import datetime, timezone, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user

from database.db import db
from database.models import Incident, IncidentNote, Log, AuditLog
from modules.severity import SeverityClassifier

incidents_bp = Blueprint("incidents", __name__)


@incidents_bp.route("/incidents")
def incidents_view():
    page = request.args.get("page", 1, type=int)
    status = request.args.get("status", "").strip()
    severity = request.args.get("severity", "").strip()
    search = request.args.get("search", "").strip()
    sort_by = request.args.get("sort_by", "last_detected")

    query = Incident.query

    if status:
        query = query.filter_by(status=status)
    if severity:
        query = query.filter_by(severity=severity.upper())
    if search:
        query = query.filter(
            (Incident.source_ip.contains(search))
            | (Incident.incident_type.contains(search))
            | (Incident.description.contains(search))
        )

    if sort_by == "first_detected":
        query = query.order_by(Incident.first_detected.desc())
    elif sort_by == "severity":
        query = query.order_by(Incident.id.desc())
    else:
        query = query.order_by(Incident.last_detected.desc())

    pagination = query.paginate(page=page, per_page=15, error_out=False)

    return render_template(
        "incidents.html",
        incidents=pagination.items,
        pagination=pagination,
        selected_status=status,
        selected_severity=severity,
        search=search,
        sort_by=sort_by,
    )


@incidents_bp.route("/incidents/<int:incident_id>")
def incident_detail(incident_id):
    incident = db.get_or_404(Incident, incident_id)

    # Fetch associated logs for this IP within the incident window (+/- 5 minutes)
    window_start = incident.first_detected - timedelta(minutes=5)
    window_end = incident.last_detected + timedelta(minutes=5)

    if hasattr(window_start, "tzinfo") and window_start.tzinfo is not None:
        window_start = window_start.replace(tzinfo=None)
    if hasattr(window_end, "tzinfo") and window_end.tzinfo is not None:
        window_end = window_end.replace(tzinfo=None)
    
    associated_logs = (
        Log.query.filter(
            Log.source_ip == incident.source_ip,
            Log.timestamp >= window_start,
            Log.timestamp <= window_end,
        )
        .order_by(Log.timestamp.desc())
        .limit(100)
        .all()
    )

    notes = incident.notes.all()

    return render_template(
        "incident_detail.html",
        incident=incident,
        associated_logs=associated_logs,
        notes=notes,
    )


@incidents_bp.route("/incidents/<int:incident_id>/status", methods=["POST"])
def update_status(incident_id):
    incident = db.get_or_404(Incident, incident_id)
    new_status = request.form.get("status", "").strip()

    valid_statuses = ["Open", "Investigating", "Resolved", "False Positive"]
    if new_status not in valid_statuses:
        flash("Invalid incident status specified.", "danger")
        return redirect(url_for("incidents.incident_detail", incident_id=incident_id))

    old_status = incident.status
    incident.status = new_status
    incident.updated_at = datetime.now(timezone.utc)

    # Add audit log
    uid = getattr(current_user, 'id', 1) or 1
    uname = getattr(current_user, 'username', 'admin') or 'admin'
    audit = AuditLog(
        user_id=uid,
        username=uname,
        action="INCIDENT_STATUS_UPDATED",
        entity_type="Incident",
        entity_id=incident.id,
        details=f"Status for Incident #{incident.id} changed from '{old_status}' to '{new_status}' by {uname}.",
    )
    db.session.add(audit)
    db.session.commit()

    flash(f"Incident #{incident.id} status successfully changed to '{new_status}'.", "success")
    return redirect(url_for("incidents.incident_detail", incident_id=incident_id))


@incidents_bp.route("/incidents/<int:incident_id>/notes", methods=["POST"])
def add_note(incident_id):
    incident = db.get_or_404(Incident, incident_id)
    note_text = request.form.get("note", "").strip()

    if not note_text:
        flash("Investigation note cannot be empty.", "warning")
        return redirect(url_for("incidents.incident_detail", incident_id=incident_id))

    uid = getattr(current_user, 'id', 1) or 1
    uname = getattr(current_user, 'username', 'admin') or 'admin'
    note = IncidentNote(
        incident_id=incident.id,
        user_id=uid,
        author_username=uname,
        note=note_text,
    )
    db.session.add(note)

    audit = AuditLog(
        user_id=uid,
        username=uname,
        action="INCIDENT_NOTE_ADDED",
        entity_type="Incident",
        entity_id=incident.id,
        details=f"Note added by {uname}: {note_text[:80]}...",
    )
    db.session.add(audit)
    db.session.commit()

    flash("Investigation note added successfully.", "success")
    return redirect(url_for("incidents.incident_detail", incident_id=incident_id))
