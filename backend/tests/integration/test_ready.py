"""Integration tests for the readiness endpoint."""

from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.database.session import SessionLocal, engine
from app.main import app

client = TestClient(app)


def _override_get_db():
    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        connection.close()


app.dependency_overrides[get_db] = _override_get_db


def test_ready_endpoint_returns_ok_when_db_available():
    """GET /api/v1/ready returns ok when PostgreSQL is reachable."""
    response = client.get("/api/v1/ready")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "datapilot-api"
