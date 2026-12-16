"""Integration tests for authentication endpoints."""

import uuid

from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.core.rate_limit import auth_rate_limiter
from app.database.session import SessionLocal, engine
from app.main import app

client = TestClient(app)


def _override_get_db():
    """Yield a test session; changes are committed so they persist across requests."""
    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.commit()
        session.close()
        connection.close()


app.dependency_overrides[get_db] = _override_get_db


def _reset_state():
    """Reset rate limiter and auth/CSRF state before each test."""
    auth_rate_limiter.reset()
    client.cookies.clear()
    if "X-CSRF-Token" in client.headers:
        del client.headers["X-CSRF-Token"]


def _unique_email(prefix: str) -> str:
    """Return a unique email so tests can rerun against a live database."""
    return f"{prefix}-{uuid.uuid4().hex[:8]}@example.com"


def test_register_valid_user():
    """POST /api/v1/auth/register creates a user and sets the auth cookie."""
    _reset_state()
    email = _unique_email("newuser")
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["access_token"] is not None
    assert data["token_type"] == "bearer"
    assert "access_token" in response.cookies


def test_register_duplicate_email():
    """Registering the same email twice returns 409."""
    _reset_state()
    email = _unique_email("dup")
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    assert response.status_code == 409, response.text


def test_register_weak_password():
    """Password shorter than 8 chars is rejected."""
    _reset_state()
    response = client.post(
        "/api/v1/auth/register",
        json={"email": _unique_email("short"), "password": "short"},
    )
    assert response.status_code in (400, 422), response.text


def test_login_valid_credentials():
    """POST /api/v1/auth/login returns a token for valid credentials."""
    _reset_state()
    email = _unique_email("loginuser")
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securePass123"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["access_token"] is not None
    assert "access_token" in response.cookies


def test_login_invalid_password():
    """POST /api/v1/auth/login returns 401 for wrong password."""
    _reset_state()
    email = _unique_email("wrong")
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "wrongPass123"},
    )
    assert response.status_code == 401, response.text


def test_login_nonexistent_user():
    """POST /api/v1/auth/login returns 401 for unknown email."""
    _reset_state()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "noone@example.com", "password": "securePass123"},
    )
    assert response.status_code == 401, response.text


def test_get_me_authenticated():
    """GET /api/v1/auth/me returns the user profile with a valid cookie."""
    _reset_state()
    email = _unique_email("me")
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securePass123"},
    )
    assert login_resp.status_code == 200, login_resp.text

    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["email"] == email
    assert data["is_active"] is True


def test_get_me_unauthenticated():
    """GET /api/v1/auth/me returns 401 without a cookie."""
    _reset_state()
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401, response.text


def test_logout_clears_cookie():
    """POST /api/v1/auth/logout clears the auth cookie."""
    _reset_state()
    email = _unique_email("logout")
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securePass123"},
    )
    assert login_resp.status_code == 200, login_resp.text
    client.headers["X-CSRF-Token"] = client.cookies.get("csrf_token") or ""

    response = client.post("/api/v1/auth/logout")
    assert response.status_code == 204, response.text

    # After logout, /me should fail
    me_response = client.get("/api/v1/auth/me")
    assert me_response.status_code == 401
