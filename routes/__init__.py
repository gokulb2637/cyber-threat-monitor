from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.logs import logs_bp
from routes.incidents import incidents_bp
from routes.alerts import alerts_bp
from routes.ip_management import ip_mgmt_bp
from routes.reports import reports_bp
from routes.settings import settings_bp

__all__ = [
    "auth_bp",
    "dashboard_bp",
    "logs_bp",
    "incidents_bp",
    "alerts_bp",
    "ip_mgmt_bp",
    "reports_bp",
    "settings_bp",
]
