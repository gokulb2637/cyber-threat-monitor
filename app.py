import os
from datetime import datetime, timezone
from pathlib import Path
from flask import Flask, render_template
from flask_login import LoginManager

from config import config_by_name
from database.db import db
from database.models import User, Alert
from database.seed import seed_database
from modules.severity import SEVERITY_COLORS


def create_app(config_name="default"):
    """Application factory for AI-Based Cybersecurity Threat Detection Platform."""
    app = Flask(__name__)
    cfg = config_by_name.get(config_name, config_by_name["default"])
    app.config.from_object(cfg)

    # Ensure required directories exist
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["REPORT_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["ML_MODEL_PATH"]).parent.mkdir(parents=True, exist_ok=True)

    # Initialize extensions
    db.init_app(app)

    login_manager = LoginManager()
    # Mini-project operates in open SOC console mode without login barrier
    login_manager.login_view = None
    login_manager.login_message = None

    class SOCAnonymousUser:
        """Default active SOC operator profile when no user session is explicitly authenticated."""
        id = 1
        username = "admin"
        role = "Administrator"
        is_authenticated = True
        is_active = True
        is_anonymous = False

        def get_id(self):
            return "1"

        def check_password(self, password):
            user = db.session.get(User, 1)
            return user.check_password(password) if user else False

        def set_password(self, password):
            user = db.session.get(User, 1)
            if user:
                user.set_password(password)

    login_manager.anonymous_user = SOCAnonymousUser
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.before_request
    def ensure_authenticated_session():
        """Ensure an active SOC Administrator user is loaded for all operations."""
        from flask_login import current_user, login_user
        if not current_user.is_authenticated or current_user.is_anonymous:
            admin_user = User.query.filter_by(username="admin").first()
            if not admin_user:
                admin_user = User.query.first()
            if admin_user:
                login_user(admin_user)

    # Register Blueprints
    from routes import (
        auth_bp,
        dashboard_bp,
        logs_bp,
        incidents_bp,
        alerts_bp,
        ip_mgmt_bp,
        reports_bp,
        settings_bp,
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(incidents_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(ip_mgmt_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(settings_bp)

    # Context processors for global template variables
    @app.context_processor
    def inject_global_vars():
        unread_count = 0
        try:
            unread_count = Alert.query.filter_by(is_read=False).count()
        except Exception:
            unread_count = 0

        return {
            "current_year": datetime.now(timezone.utc).year,
            "current_time_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "unread_alerts_count": unread_count,
            "severity_colors": SEVERITY_COLORS,
        }

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template("errors/500.html"), 500

    # Auto-initialize database tables and seed data if not testing
    with app.app_context():
        if not app.config.get("TESTING"):
            db.create_all()
            seed_database()

    return app


app = create_app(os.environ.get("FLASK_ENV", "default"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
