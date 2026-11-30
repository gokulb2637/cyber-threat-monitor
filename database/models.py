from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from database.db import db


def get_utc_now():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(32), default="Administrator", nullable=False)
    created_at = db.Column(db.DateTime, default=get_utc_now)
    is_active = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "is_active": self.is_active,
        }


class UploadedFile(db.Model):
    __tablename__ = "uploaded_files"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(256), nullable=False)
    original_filename = db.Column(db.String(256), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    uploaded_by = db.Column(db.String(64), default="admin")
    file_size = db.Column(db.Integer, default=0)
    upload_time = db.Column(db.DateTime, default=get_utc_now)
    processing_status = db.Column(db.String(32), default="PENDING")  # PENDING, COMPLETED, FAILED
    total_lines = db.Column(db.Integer, default=0)
    parsed_lines = db.Column(db.Integer, default=0)
    invalid_lines = db.Column(db.Integer, default=0)

    # Relationships
    logs = db.relationship("Log", backref="uploaded_file", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "original_filename": self.original_filename,
            "uploaded_by": self.uploaded_by,
            "file_size": self.file_size,
            "upload_time": self.upload_time.isoformat() if self.upload_time else None,
            "processing_status": self.processing_status,
            "total_lines": self.total_lines,
            "parsed_lines": self.parsed_lines,
            "invalid_lines": self.invalid_lines,
        }


class Log(db.Model):
    __tablename__ = "logs"

    id = db.Column(db.Integer, primary_key=True)
    uploaded_file_id = db.Column(db.Integer, db.ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=True, index=True)
    timestamp = db.Column(db.DateTime, nullable=False, index=True)
    source_ip = db.Column(db.String(64), nullable=False, index=True)
    username = db.Column(db.String(64), nullable=True, index=True)
    http_method = db.Column(db.String(16), nullable=True)
    requested_resource = db.Column(db.String(512), nullable=True)
    status_code = db.Column(db.Integer, nullable=True)
    event_type = db.Column(db.String(64), nullable=False, index=True)
    event_category = db.Column(db.String(64), nullable=True)
    user_agent = db.Column(db.String(512), nullable=True)
    raw_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=get_utc_now)

    def to_dict(self):
        return {
            "id": self.id,
            "uploaded_file_id": self.uploaded_file_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "source_ip": self.source_ip,
            "username": self.username,
            "http_method": self.http_method,
            "requested_resource": self.requested_resource,
            "status_code": self.status_code,
            "event_type": self.event_type,
            "event_category": self.event_category,
            "user_agent": self.user_agent,
            "raw_message": self.raw_message,
        }


class Incident(db.Model):
    __tablename__ = "incidents"

    id = db.Column(db.Integer, primary_key=True)
    incident_type = db.Column(db.String(64), nullable=False, index=True)
    source_ip = db.Column(db.String(64), nullable=False, index=True)
    severity = db.Column(db.String(32), nullable=False, index=True)  # CRITICAL, HIGH, MEDIUM, LOW
    detection_method = db.Column(db.String(64), nullable=False)     # RULE_BASED, MACHINE_LEARNING, HYBRID
    description = db.Column(db.Text, nullable=False)
    observed_value = db.Column(db.String(128), nullable=True)
    threshold_value = db.Column(db.String(128), nullable=True)
    first_detected = db.Column(db.DateTime, nullable=False)
    last_detected = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(32), default="Open", nullable=False, index=True)  # Open, Investigating, Resolved, False Positive
    created_at = db.Column(db.DateTime, default=get_utc_now)
    updated_at = db.Column(db.DateTime, default=get_utc_now, onupdate=get_utc_now)

    # Relationships
    alerts = db.relationship("Alert", backref="incident", cascade="all, delete-orphan", lazy="dynamic")
    notes = db.relationship("IncidentNote", backref="incident", cascade="all, delete-orphan", lazy="dynamic", order_by="IncidentNote.created_at.desc()")

    def to_dict(self):
        return {
            "id": self.id,
            "incident_type": self.incident_type,
            "source_ip": self.source_ip,
            "severity": self.severity,
            "detection_method": self.detection_method,
            "description": self.description,
            "observed_value": self.observed_value,
            "threshold_value": self.threshold_value,
            "first_detected": self.first_detected.isoformat() if self.first_detected else None,
            "last_detected": self.last_detected.isoformat() if self.last_detected else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "notes_count": self.notes.count(),
        }


class Alert(db.Model):
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)
    incident_id = db.Column(db.Integer, db.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=True, index=True)
    title = db.Column(db.String(256), nullable=False)
    message = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(32), nullable=False, index=True)
    detection_method = db.Column(db.String(64), default="RULE_BASED")
    source_ip = db.Column(db.String(64), nullable=True, index=True)
    is_read = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=get_utc_now)

    def to_dict(self):
        return {
            "id": self.id,
            "incident_id": self.incident_id,
            "title": self.title,
            "message": self.message,
            "severity": self.severity,
            "detection_method": self.detection_method,
            "source_ip": self.source_ip,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class BlockedIP(db.Model):
    __tablename__ = "blocked_ips"

    id = db.Column(db.Integer, primary_key=True)
    ip_address = db.Column(db.String(64), unique=True, nullable=False, index=True)
    reason = db.Column(db.String(256), nullable=False)
    added_at = db.Column(db.DateTime, default=get_utc_now)
    added_by = db.Column(db.String(64), default="System")

    def to_dict(self):
        return {
            "id": self.id,
            "ip_address": self.ip_address,
            "reason": self.reason,
            "added_at": self.added_at.isoformat() if self.added_at else None,
            "added_by": self.added_by,
        }


class DetectionRule(db.Model):
    __tablename__ = "detection_rules"

    id = db.Column(db.Integer, primary_key=True)
    rule_name = db.Column(db.String(128), unique=True, nullable=False)
    rule_type = db.Column(db.String(64), nullable=False)
    threshold = db.Column(db.Float, default=0.0)
    time_window = db.Column(db.Integer, default=60)  # in seconds
    severity = db.Column(db.String(32), default="HIGH")
    is_enabled = db.Column(db.Boolean, default=True)
    description = db.Column(db.String(256), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "rule_name": self.rule_name,
            "rule_type": self.rule_type,
            "threshold": self.threshold,
            "time_window": self.time_window,
            "severity": self.severity,
            "is_enabled": self.is_enabled,
            "description": self.description,
        }


class IncidentNote(db.Model):
    __tablename__ = "incident_notes"

    id = db.Column(db.Integer, primary_key=True)
    incident_id = db.Column(db.Integer, db.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    author_username = db.Column(db.String(64), default="Administrator")
    note = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=get_utc_now)

    def to_dict(self):
        return {
            "id": self.id,
            "incident_id": self.incident_id,
            "user_id": self.user_id,
            "author_username": self.author_username,
            "note": self.note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    username = db.Column(db.String(64), default="System")
    action = db.Column(db.String(128), nullable=False)
    entity_type = db.Column(db.String(64), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, nullable=True)
    timestamp = db.Column(db.DateTime, default=get_utc_now, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "details": self.details,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class ReportHistory(db.Model):
    __tablename__ = "report_history"

    id = db.Column(db.Integer, primary_key=True)
    report_name = db.Column(db.String(256), nullable=False)
    report_type = db.Column(db.String(16), nullable=False)  # PDF, CSV
    file_path = db.Column(db.String(512), nullable=False)
    start_date = db.Column(db.DateTime, nullable=True)
    end_date = db.Column(db.DateTime, nullable=True)
    total_logs = db.Column(db.Integer, default=0)
    total_incidents = db.Column(db.Integer, default=0)
    generated_by = db.Column(db.String(64), default="Administrator")
    generated_at = db.Column(db.DateTime, default=get_utc_now)

    def to_dict(self):
        return {
            "id": self.id,
            "report_name": self.report_name,
            "report_type": self.report_type,
            "file_path": self.file_path,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "total_logs": self.total_logs,
            "total_incidents": self.total_incidents,
            "generated_by": self.generated_by,
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
        }
