from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from database.models import User, AuditLog
from database.db import db

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.dashboard_view"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        if not username or not password:
            flash("Please provide both username and password.", "danger")
            return render_template("login.html")

        user = User.query.filter_by(username=username).first()
        if not user or not user.check_password(password):
            flash("Invalid username or password.", "danger")
            return render_template("login.html")

        if not user.is_active:
            flash("This user account is currently deactivated. Contact security admin.", "danger")
            return render_template("login.html")

        login_user(user, remember=remember)

        # Audit login
        audit = AuditLog(
            user_id=user.id,
            username=user.username,
            action="USER_LOGIN_SUCCESS",
            entity_type="User",
            entity_id=user.id,
            details=f"User {user.username} successfully authenticated into SOC Console.",
        )
        db.session.add(audit)
        db.session.commit()

        next_page = request.args.get("next")
        if not next_page or not next_page.startswith("/"):
            next_page = url_for("dashboard.dashboard_view")
        return redirect(next_page)

    return render_template("login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    username = current_user.username
    user_id = current_user.id
    logout_user()

    audit = AuditLog(
        user_id=user_id,
        username=username,
        action="USER_LOGOUT",
        entity_type="User",
        entity_id=user_id,
        details=f"User {username} logged out.",
    )
    db.session.add(audit)
    db.session.commit()

    flash("You have been securely logged out.", "info")
    return redirect(url_for("auth.login"))
