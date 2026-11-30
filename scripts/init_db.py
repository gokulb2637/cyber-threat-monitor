import sys
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import create_app
from database.db import db
from database.seed import seed_database


def init_database():
    app = create_app("development")
    with app.app_context():
        print("[*] Creating all database tables in cybersecurity.db...")
        db.create_all()
        print("[*] Seeding default administrator, detection rules, and blacklist...")
        seed_database()
        print("[+] Database initialization completed successfully.")


if __name__ == "__main__":
    init_database()
