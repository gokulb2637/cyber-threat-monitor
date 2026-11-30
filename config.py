import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "soc-default-super-secret-key-329487293")
    
    # Database
    db_file = (BASE_DIR / "instance" / "cybersecurity.db").resolve()
    db_file.parent.mkdir(parents=True, exist_ok=True)
    raw_db_url = os.environ.get("DATABASE_URL")
    if raw_db_url and ":memory:" in raw_db_url:
        SQLALCHEMY_DATABASE_URI = raw_db_url
    elif raw_db_url and raw_db_url.startswith("sqlite:///") and len(raw_db_url) > 10 and not raw_db_url.endswith("cybersecurity.db"):
        SQLALCHEMY_DATABASE_URI = raw_db_url
    else:
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{db_file.as_posix()}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Directories
    UPLOAD_FOLDER = BASE_DIR / os.environ.get("UPLOAD_FOLDER", "uploads")
    REPORT_FOLDER = BASE_DIR / "reports"
    ML_MODEL_PATH = BASE_DIR / os.environ.get("ML_MODEL_PATH", "ml_models/isolation_forest.joblib")
    
    # File Upload Limits (16 MB)
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))
    ALLOWED_EXTENSIONS = {"log", "txt", "csv"}

    # Session Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False  # Set to True if serving over HTTPS


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True


class TestingConfig(Config):
    """Testing configuration with in-memory or test SQLite database."""
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
