import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(scope="module")
def application():
    # A dedicated TEST_DATABASE_URL makes it hard to accidentally test against
    # a real environment. CI uses its local PostgreSQL; local tests use SQLite.
    test_url = os.environ.get("TEST_DATABASE_URL", "sqlite://")
    parsed = urlparse(test_url)
    if test_url != "sqlite://" and (
        parsed.hostname not in {"localhost", "127.0.0.1"} or parsed.path != "/superstore_test"
    ):
        raise RuntimeError("TEST_DATABASE_URL must point to a local superstore_test database.")
    os.environ["DATABASE_URL"] = test_url
    os.environ["FLASK_SECRET_KEY"] = "test-secret"
    os.environ["APP_ENV"] = "test"
    os.environ["SESSION_COOKIE_SECURE"] = "false"
    from app import app
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def client(application):
    return application.test_client()


def form_token(client, path):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def test_root_redirects_to_login(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"
    assert response.json["database"] == "reachable"


def test_protected_api(client):
    assert client.get("/api/analytics").status_code == 401


def test_csrf_required(client):
    assert client.post("/login", data={"identity": "test@example.com", "password": "password1"}).status_code == 400


def test_register_login_analytics_logout(client):
    email = f"ci-{uuid4().hex}@example.com"
    password = "TestPassword123"
    response = client.post("/register", data={
        "full_name": "CI Tester", "email": email, "password": password,
        "confirm_password": password, "csrf_token": form_token(client, "/register"),
    })
    assert response.status_code == 302
    response = client.post("/login", data={
        "identity": email, "password": password, "csrf_token": form_token(client, "/login"),
    })
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")
    assert client.get("/dashboard").status_code == 200
    analytics = client.get("/api/analytics")
    assert analytics.status_code == 200
    assert analytics.json["summary"]["sales"] > 0
    assert analytics.json["summary"]["orders"] > 0
    assert client.post("/logout", data={"csrf_token": form_token(client, "/dashboard")}).status_code == 302
    assert client.get("/api/analytics").status_code == 401
