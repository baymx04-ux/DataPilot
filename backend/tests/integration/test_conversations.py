"""Integration tests for conversation endpoints."""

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


def _register_and_login(email: str = "conv@example.com") -> TestClient:
    """Register a user and return an authenticated test client."""
    client.cookies.clear()
    auth_rate_limiter.reset()
    client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "securePass123"},
    )
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "securePass123"},
    )
    assert resp.status_code == 200, resp.text
    return client


def _upload_csv(c: TestClient, name: str = "data.csv") -> str:
    """Upload a CSV and return the dataset ID."""
    csv_content = b"name,age\nAlice,30\nBob,25\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": (name, csv_content, "text/csv")},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_create_conversation():
    """POST /api/v1/conversations creates a conversation for a user's dataset."""
    c = _register_and_login("create_conv@example.com")
    dataset_id = _upload_csv(c)

    response = c.post(
        "/api/v1/conversations",
        json={"dataset_id": dataset_id, "title": "My analysis"},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["dataset_id"] == dataset_id
    assert data["title"] == "My analysis"
    assert data["id"] is not None


def test_create_conversation_invalid_dataset_id():
    """POST /api/v1/conversations rejects malformed dataset IDs."""
    c = _register_and_login("bad_id@example.com")
    response = c.post(
        "/api/v1/conversations",
        json={"dataset_id": "not-a-uuid"},
    )
    assert response.status_code == 400, response.text


def test_create_conversation_nonexistent_dataset():
    """POST /api/v1/conversations rejects unknown dataset IDs."""
    c = _register_and_login("nonexist@example.com")
    response = c.post(
        "/api/v1/conversations",
        json={"dataset_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert response.status_code == 404, response.text


def test_create_conversation_dataset_not_owned():
    """Users cannot create conversations for datasets owned by others."""
    c1 = _register_and_login("owner@example.com")
    dataset_id = _upload_csv(c1)

    c2 = _register_and_login("other@example.com")
    response = c2.post(
        "/api/v1/conversations",
        json={"dataset_id": dataset_id},
    )
    assert response.status_code == 404, response.text


def test_list_conversations_empty():
    """GET /api/v1/conversations returns empty list when none exist."""
    c = _register_and_login("empty_conv@example.com")
    response = c.get("/api/v1/conversations")
    assert response.status_code == 200, response.text
    assert response.json() == []


def test_list_conversations():
    """GET /api/v1/conversations lists user's conversations."""
    c = _register_and_login("list_conv@example.com")
    dataset_id = _upload_csv(c)

    c.post(
        "/api/v1/conversations",
        json={"dataset_id": dataset_id, "title": "First"},
    )
    c.post(
        "/api/v1/conversations",
        json={"dataset_id": dataset_id, "title": "Second"},
    )

    response = c.get("/api/v1/conversations")
    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data) == 2
    titles = {item["title"] for item in data}
    assert titles == {"First", "Second"}


def test_get_messages_empty():
    """GET /api/v1/conversations/{id}/messages returns empty for new conversation."""
    c = _register_and_login("msg_empty@example.com")
    dataset_id = _upload_csv(c)

    conv_resp = c.post(
        "/api/v1/conversations",
        json={"dataset_id": dataset_id, "title": "No messages"},
    )
    conv_id = conv_resp.json()["id"]

    response = c.get(f"/api/v1/conversations/{conv_id}/messages")
    assert response.status_code == 200, response.text
    assert response.json() == []


def test_add_and_get_messages():
    """POST then GET messages round-trips correctly."""
    c = _register_and_login("msg_example@example.com")
    dataset_id = _upload_csv(c)

    conv_resp = c.post(
        "/api/v1/conversations",
        json={"dataset_id": dataset_id, "title": "Chat"},
    )
    conv_id = conv_resp.json()["id"]

    # Add user message
    resp = c.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"role": "user", "content": "What is the average age?"},
    )
    assert resp.status_code == 201, resp.text
    user_msg = resp.json()
    assert user_msg["role"] == "user"
    assert user_msg["content"] == "What is the average age?"

    # Add assistant message
    resp = c.post(
        f"/api/v1/conversations/{conv_id}/messages",
        json={"role": "assistant", "content": "The average age is 27.5."},
    )
    assert resp.status_code == 201, resp.text
    assistant_msg = resp.json()
    assert assistant_msg["role"] == "assistant"

    # Retrieve messages
    response = c.get(f"/api/v1/conversations/{conv_id}/messages")
    assert response.status_code == 200, response.text
    messages = response.json()
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[1]["role"] == "assistant"


def test_get_messages_nonexistent_conversation():
    """GET /api/v1/conversations/{id}/messages returns 404 for unknown ID."""
    c = _register_and_login("no_conv@example.com")
    response = c.get(
        "/api/v1/conversations/00000000-0000-0000-0000-000000000000/messages"
    )
    assert response.status_code == 404, response.text


def test_add_message_nonexistent_conversation():
    """POST /api/v1/conversations/{id}/messages returns 404 for unknown ID."""
    c = _register_and_login("no_conv2@example.com")
    response = c.post(
        "/api/v1/conversations/00000000-0000-0000-0000-000000000000/messages",
        json={"role": "user", "content": "hello"},
    )
    assert response.status_code == 404, response.text


def test_conversation_requires_auth():
    """Conversation endpoints require authentication."""
    client.cookies.clear()
    auth_rate_limiter.reset()
    response = client.get("/api/v1/conversations")
    assert response.status_code == 401, response.text

    response = client.post(
        "/api/v1/conversations",
        json={"dataset_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert response.status_code == 401, response.text

    response = client.get(
        "/api/v1/conversations/00000000-0000-0000-0000-000000000000/messages"
    )
    assert response.status_code == 401, response.text
