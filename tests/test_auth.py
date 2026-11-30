import pytest
from app import create_app
from database.db import db
from database.models import User


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        # Seed test user
        user = User(username="admin", role="Administrator")
        user.set_password("admin")
        db.session.add(user)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_login_page_renders(client):
    res = client.get("/login")
    assert res.status_code == 200
    assert b"Operator Username" in res.data


def test_valid_login(client):
    res = client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Security Operations Center Dashboard" in res.data or b"Aegis SOC" in res.data


def test_invalid_login(client):
    res = client.post("/login", data={"username": "admin", "password": "wrongpassword"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Invalid username or password" in res.data


def test_protected_route_requires_auth(client):
    res = client.get("/dashboard", follow_redirects=False)
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]


def test_logout(client):
    # Login first
    client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)
    # Logout
    res = client.get("/logout", follow_redirects=True)
    assert res.status_code == 200
    assert b"Operator Username" in res.data
