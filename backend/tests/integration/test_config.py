"""Integration tests for the authenticated public config endpoint."""

import uuid

from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.core.config import settings
from app.core.rate_limit import auth_rate_limiter
from app.database.session import SessionLocal, engine
from app.main import app


def _override_get_db():
    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.commit()
        session.close()
        connection.close()


app.dependency_overrides[get_db] = _override_get_db


def _unique_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local}-{uuid.uuid4().hex[:8]}@{domain or 'example.com'}"


def _register_and_login(email: str = "config@example.com") -> TestClient:
    c = TestClient(app)
    auth_rate_limiter.reset()
    unique_email = _unique_email(email)
    c.post(
        "/api/v1/auth/register",
        json={"email": unique_email, "password": "securePass123"},
    )
    resp = c.post(
        "/api/v1/auth/login",
        json={"email": unique_email, "password": "securePass123"},
    )
    assert resp.status_code == 200, resp.text
    return c


def test_config_requires_auth():
    c = TestClient(app)
    c.cookies.clear()
    response = c.get("/api/v1/config")
    assert response.status_code == 401, response.text


def test_config_returns_public_settings_without_secrets():
    c = _register_and_login("config_ok@example.com")
    response = c.get("/api/v1/config")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["app_name"] == settings.APP_NAME
    assert data["max_upload_size_mb"] == settings.MAX_UPLOAD_SIZE_MB
    assert data["max_csv_rows"] == settings.MAX_CSV_ROWS
    assert data["max_csv_columns"] == settings.MAX_CSV_COLUMNS
    assert data["sandbox_timeout_seconds"] == settings.SANDBOX_TIMEOUT_SECONDS
    assert data["max_agent_attempts"] == settings.MAX_AGENT_ATTEMPTS

    serialized = str(data).lower()
    for forbidden in (
        "api_key",
        "secret",
        "password",
        "database_url",
        "docker",
        "sandbox_image",
    ):
        assert forbidden not in serialized
    if settings.GEMINI_API_KEY:
        assert settings.GEMINI_API_KEY not in str(data)
    if settings.APP_SECRET_KEY:
        assert settings.APP_SECRET_KEY not in str(data)
