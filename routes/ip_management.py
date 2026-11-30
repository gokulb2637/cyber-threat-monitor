from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user

from database.db import db
from database.models import BlockedIP, Log, AuditLog
from modules.ip_analyzer import validate_ip_string

ip_mgmt_bp = Blueprint("ip_mgmt", __name__)


@ip_mgmt_bp.route("/ip-management")
def ip_management_view():
    blocked_ips = BlockedIP.query.order_by(BlockedIP.added_at.desc()).all()
    
    # Calculate matching events count and last detected time from Log table for each IP
    enriched_ips = []
    for item in blocked_ips:
        match_query = Log.query.filter_by(source_ip=item.ip_address)
        count = match_query.count()
        last_log = match_query.order_by(Log.timestamp.desc()).first()
        enriched_ips.append({
            "id": item.id,
            "ip_address": item.ip_address,
            "reason": item.reason,
            "added_at": item.added_at,
            "added_by": item.added_by,
            "match_count": count,
            "last_detected": last_log.timestamp if last_log else None,
            "status": "Active Blocklist",
        })

    return render_template("ip_management.html", blocked_ips=enriched_ips)


@ip_mgmt_bp.route("/ip-management/add", methods=["POST"])
def add_ip():
    ip_raw = request.form.get("ip_address", "").strip()
    reason = request.form.get("reason", "").strip()

    if not ip_raw:
        flash("IP address cannot be blank.", "danger")
        return redirect(url_for("ip_mgmt.ip_management_view"))

    is_valid, normalized_ip = validate_ip_string(ip_raw)
    if not is_valid:
        flash(f"Invalid IP address: {normalized_ip}", "danger")
        return redirect(url_for("ip_mgmt.ip_management_view"))

    if not reason:
        reason = "Manual administrator blacklist entry"

    existing = BlockedIP.query.filter_by(ip_address=normalized_ip).first()
    if existing:
        flash(f"IP address {normalized_ip} is already on the blacklist.", "warning")
        return redirect(url_for("ip_mgmt.ip_management_view"))

    uname = getattr(current_user, 'username', 'admin') or 'admin'
    uid = getattr(current_user, 'id', 1) or 1

    new_blocked = BlockedIP(
        ip_address=normalized_ip,
        reason=reason,
        added_by=uname,
    )
    db.session.add(new_blocked)

    audit = AuditLog(
        user_id=uid,
        username=uname,
        action="IP_BLACKLIST_ADDED",
        entity_type="BlockedIP",
        details=f"Added {normalized_ip} to threat blacklist. Reason: {reason}",
    )
    db.session.add(audit)
    db.session.commit()

    flash(f"IP address {normalized_ip} successfully added to the blacklist.", "success")
    return redirect(url_for("ip_mgmt.ip_management_view"))


@ip_mgmt_bp.route("/ip-management/delete/<int:ip_id>", methods=["POST"])
def delete_ip(ip_id):
    item = db.get_or_404(BlockedIP, ip_id)
    ip_str = item.ip_address

    db.session.delete(item)

    uname = getattr(current_user, 'username', 'admin') or 'admin'
    uid = getattr(current_user, 'id', 1) or 1

    audit = AuditLog(
        user_id=uid,
        username=uname,
        action="IP_BLACKLIST_REMOVED",
        entity_type="BlockedIP",
        entity_id=ip_id,
        details=f"Removed {ip_str} from threat blacklist by {uname}.",
    )
    db.session.add(audit)
    db.session.commit()

    flash(f"IP address {ip_str} has been removed from the blacklist.", "info")
    return redirect(url_for("ip_mgmt.ip_management_view"))
