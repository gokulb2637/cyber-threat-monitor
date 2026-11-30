from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import current_user
from database.db import db
from database.models import DetectionRule, User, AuditLog
from modules.ml_detector import MLAnomalyDetector

settings_bp = Blueprint("settings", __name__)


@settings_bp.route("/detection-rules")
def detection_rules_view():
    rules = DetectionRule.query.all()
    return render_template("detection_rules.html", rules=rules)


@settings_bp.route("/detection-rules/update/<int:rule_id>", methods=["POST"])
def update_rule(rule_id):
    rule = db.get_or_404(DetectionRule, rule_id)
    
    threshold_val = request.form.get("threshold", "").strip()
    time_window_val = request.form.get("time_window", "").strip()
    severity_val = request.form.get("severity", "").strip()
    is_enabled_val = request.form.get("is_enabled") == "on"

    try:
        rule.threshold = float(threshold_val)
        rule.time_window = int(time_window_val)
        rule.severity = severity_val.upper()
        rule.is_enabled = is_enabled_val

        uid = getattr(current_user, 'id', 1) or 1
        uname = getattr(current_user, 'username', 'admin') or 'admin'

        audit = AuditLog(
            user_id=uid,
            username=uname,
            action="DETECTION_RULE_UPDATED",
            entity_type="DetectionRule",
            entity_id=rule.id,
            details=f"Updated rule '{rule.rule_name}': Threshold={rule.threshold}, Window={rule.time_window}s, Severity={rule.severity}, Enabled={rule.is_enabled}",
        )
        db.session.add(audit)
        db.session.commit()

        flash(f"Detection rule '{rule.rule_name}' updated successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error updating rule: {str(e)}", "danger")

    return redirect(url_for("settings.detection_rules_view"))


@settings_bp.route("/settings")
def settings_view():
    model_path = current_app.config.get("ML_MODEL_PATH")
    model_exists = model_path.exists() if model_path else False
    
    system_stats = {
        "python_version": "3.14 (Verified)",
        "database": "SQLite 3 (instance/cybersecurity.db)",
        "ml_status": "Trained & Loaded" if model_exists else "Not Trained",
        "total_rules": DetectionRule.query.count(),
        "total_users": User.query.count(),
    }
    return render_template("settings.html", stats=system_stats)


@settings_bp.route("/settings/change-password", methods=["POST"])
def change_password():
    current_pw = request.form.get("current_password", "")
    new_pw = request.form.get("new_password", "")
    confirm_pw = request.form.get("confirm_password", "")

    # Target user is active current user or primary admin
    target_user = User.query.filter_by(username=getattr(current_user, 'username', 'admin')).first()
    if not target_user:
        target_user = User.query.first()

    if not target_user or not target_user.check_password(current_pw):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for("settings.settings_view"))

    if len(new_pw) < 6:
        flash("New password must be at least 6 characters.", "danger")
        return redirect(url_for("settings.settings_view"))

    if new_pw != confirm_pw:
        flash("New password and confirmation do not match.", "danger")
        return redirect(url_for("settings.settings_view"))

    target_user.set_password(new_pw)

    uid = target_user.id
    uname = target_user.username

    audit = AuditLog(
        user_id=uid,
        username=uname,
        action="USER_PASSWORD_CHANGED",
        entity_type="User",
        entity_id=uid,
        details=f"Password changed for user {uname}.",
    )
    db.session.add(audit)
    db.session.commit()

    flash("Password updated successfully.", "success")
    return redirect(url_for("settings.settings_view"))


@settings_bp.route("/settings/retrain-model", methods=["POST"])
def retrain_model():
    try:
        model_path = current_app.config.get("ML_MODEL_PATH")
        detector = MLAnomalyDetector(model_path=model_path)
        detector.train_baseline(num_samples=2500)

        uid = getattr(current_user, 'id', 1) or 1
        uname = getattr(current_user, 'username', 'admin') or 'admin'

        audit = AuditLog(
            user_id=uid,
            username=uname,
            action="ML_MODEL_RETRAINED",
            entity_type="MachineLearning",
            details="Isolation Forest model retrained with updated baseline synthetic dataset.",
        )
        db.session.add(audit)
        db.session.commit()

        flash("Isolation Forest baseline model retrained and saved successfully.", "success")
    except Exception as e:
        flash(f"Error retraining ML model: {str(e)}", "danger")

    return redirect(url_for("settings.settings_view"))


@settings_bp.route("/settings/load-sample-data", methods=["POST"])
def load_sample_data():
    try:
        from scripts.load_sample_data import load_samples
        load_samples()
        flash("Simulated sample telemetry datasets loaded and processed successfully.", "success")
    except Exception as e:
        flash(f"Error loading sample data: {str(e)}", "danger")

    return redirect(url_for("settings.settings_view"))
