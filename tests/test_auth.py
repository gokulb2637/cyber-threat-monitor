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


def test_direct_root_and_dashboard_access_without_login(client):
    """Verify that root / and /dashboard load immediately without prompting for credentials."""
    res_root = client.get("/")
    assert res_root.status_code == 200
    assert b"Aegis SOC" in res_root.data

    res_dash = client.get("/dashboard")
    assert res_dash.status_code == 200
    assert b"Security Operations Center Dashboard" in res_dash.data


def test_login_route_redirects_to_dashboard(client):
    """Verify that /login route bypasses login and immediately redirects to dashboard."""
    res = client.get("/login", follow_redirects=False)
    assert res.status_code == 302
    assert "/" in res.headers["Location"]

    res_post = client.post("/login", data={"username": "admin", "password": "admin"}, follow_redirects=True)
    assert res_post.status_code == 200
    assert b"Aegis SOC" in res_post.data


def test_logout_route_redirects_to_dashboard(client):
    """Verify that /logout route redirects directly to dashboard without error."""
    res = client.get("/logout", follow_redirects=False)
    assert res.status_code == 302


def test_all_core_routes_accessible_without_auth(client):
    """Verify that all core application views are directly accessible without authentication."""
    routes = [
        "/",
        "/dashboard",
        "/upload",
        "/logs",
        "/alerts",
        "/incidents",
        "/ip-management",
        "/reports",
        "/settings",
        "/detection-rules",
    ]
    for route in routes:
        res = client.get(route, follow_redirects=True)
        assert res.status_code == 200, f"Route {route} failed with status {res.status_code}"

