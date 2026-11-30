from flask import Blueprint, redirect, url_for
from flask_login import login_user, logout_user, current_user
from database.models import User, AuditLog
from database.db import db

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Directly redirect to the SOC Overview dashboard since authentication is removed."""
    return redirect(url_for("dashboard.dashboard_view"))


@auth_bp.route("/logout")
def logout():
    """Directly redirect to the SOC Overview dashboard."""
    return redirect(url_for("dashboard.dashboard_view"))
