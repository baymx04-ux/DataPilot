"""Integration tests for analysis API routes (Prompt 24).

Tests cover:
* Complete API flow: register, login, upload CSV, create conversation,
  add message, get analysis run, get code, get verification
* Unauthorized access to analysis endpoints
* Cross-user access (user A cannot access user B's analysis)
* Failure handling (non-existent run, etc.)
"""

from datetime import datetime, timezone, timedelta
import uuid

from fastapi.testclient import TestClient

from app.api.deps import get_db, get_orchestrator
from app.core.rate_limit import auth_rate_limiter
from app.database.session import SessionLocal, Session, engine
from app.database.models.analysis_run import AnalysisRun
from app.database.models.conversation import Conversation
from app.database.models.dataset import Dataset
from app.database.models.execution_log import ExecutionLog
from app.database.models.message import Message
from app.database.models.user import User
from app.database.models.verification_result import VerificationResult
from app.main import app
from app.services.orchestrator.schemas import (
    AnalysisRunResponse,
    MethodDetails,
    TableData,
    VerificationDetails,
)
from app.services.sandbox.output import ChartSpec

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


def _unique_email(email: str) -> str:
    """Append a unique suffix so tests can rerun against a live database."""
    local, _, domain = email.partition("@")
    return f"{local}-{uuid.uuid4().hex[:8]}@{domain or 'example.com'}"


def _register_and_login(email: str = "analysis@example.com") -> TestClient:
    """Register a user and return an isolated authenticated test client."""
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
    csrf_token = c.cookies.get("csrf_token")
    if csrf_token:
        c.headers["X-CSRF-Token"] = csrf_token
    return c


def _upload_csv(c: TestClient, name: str = "data.csv") -> str:
    """Upload a CSV and return the dataset ID."""
    csv_content = b"name,age,city\nAlice,30,NYC\nBob,25,LA\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": (name, csv_content, "text/csv")},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _create_conversation(c: TestClient, dataset_id: str, title: str = "Test"):
    """Create a conversation and return its ID."""
    response = c.post(
        "/api/v1/conversations",
        json={"dataset_id": dataset_id, "title": title},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _add_message(c: TestClient, conversation_id: str, role: str, content: str):
    """Add a message to a conversation."""
    response = c.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"role": role, "content": content},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_conversation_get_by_id():
    """GET /api/v1/conversations/{id} returns conversation details."""
    c = _register_and_login("conv_get@example.com")
    dataset_id = _upload_csv(c)
    conv_id = _create_conversation(c, dataset_id, "My Analysis")

    response = c.get(f"/api/v1/conversations/{conv_id}")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["id"] == conv_id
    assert data["dataset_id"] == dataset_id
    assert data["title"] == "My Analysis"
    assert data["created_at"] is not None


def test_conversation_get_by_id_not_found():
    """GET /api/v1/conversations/{id} returns 404 for unknown ID."""
    c = _register_and_login("conv_get_nf@example.com")
    response = c.get(
        "/api/v1/conversations/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404, response.text


def test_conversation_get_by_id_ownership():
    """Users cannot access another user's conversation."""
    c1 = _register_and_login("conv_owner@example.com")
    dataset_id = _upload_csv(c1)
    conv_id = _create_conversation(c1, dataset_id, "Owner's Conversation")

    c2 = _register_and_login("conv_other@example.com")
    response = c2.get(f"/api/v1/conversations/{conv_id}")
    assert response.status_code == 404, response.text


def test_delete_conversation():
    """DELETE /api/v1/conversations/{id} removes the conversation."""
    c = _register_and_login("conv_delete@example.com")
    dataset_id = _upload_csv(c)
    conv_id = _create_conversation(c, dataset_id, "To Delete")

    response = c.delete(f"/api/v1/conversations/{conv_id}")
    assert response.status_code == 204, response.text

    # Conversation should no longer be accessible
    get_resp = c.get(f"/api/v1/conversations/{conv_id}")
    assert get_resp.status_code == 404, get_resp.text

    # List should be empty
    list_resp = c.get("/api/v1/conversations")
    assert list_resp.status_code == 200, list_resp.text
    assert list_resp.json() == []


def test_delete_conversation_not_found():
    """DELETE /api/v1/conversations/{id} returns 404 for unknown ID."""
    c = _register_and_login("conv_delete_nf@example.com")
    response = c.delete(
        "/api/v1/conversations/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404, response.text


def test_delete_conversation_ownership():
    """Users cannot delete another user's conversation."""
    c1 = _register_and_login("conv_del_owner@example.com")
    dataset_id = _upload_csv(c1)
    conv_id = _create_conversation(c1, dataset_id, "Owner's")

    c2 = _register_and_login("conv_del_other@example.com")
    response = c2.delete(f"/api/v1/conversations/{conv_id}")
    assert response.status_code == 404, response.text

    # Owner's conversation should still exist
    get_resp = c1.get(f"/api/v1/conversations/{conv_id}")
    assert get_resp.status_code == 200, get_resp.text


def test_analysis_requires_auth():
    """Analysis endpoints require authentication."""
    client.cookies.clear()
    auth_rate_limiter.reset()
    response = client.get("/api/v1/analysis/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 401, response.text

    response = client.get(
        "/api/v1/analysis/00000000-0000-0000-0000-000000000000/code"
    )
    assert response.status_code == 401, response.text

    response = client.get(
        "/api/v1/analysis/00000000-0000-0000-0000-000000000000/verification"
    )
    assert response.status_code == 401, response.text


def test_analysis_run_not_found():
    """GET /api/v1/analysis/{run_id} returns 404 for unknown run."""
    c = _register_and_login("analysis_nf@example.com")
    response = c.get(
        "/api/v1/analysis/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404, response.text


def test_analysis_code_not_found():
    """GET /api/v1/analysis/{run_id}/code returns 404 for unknown run."""
    c = _register_and_login("analysis_code_nf@example.com")
    response = c.get(
        "/api/v1/analysis/00000000-0000-0000-0000-000000000000/code"
    )
    assert response.status_code == 404, response.text


def test_analysis_verification_not_found():
    """GET /api/v1/analysis/{run_id}/verification returns 404 for unknown run."""
    c = _register_and_login("analysis_ver_nf@example.com")
    response = c.get(
        "/api/v1/analysis/00000000-0000-0000-0000-000000000000/verification"
    )
    assert response.status_code == 404, response.text


def test_conversation_delete_requires_auth():
    """DELETE /api/v1/conversations/{id} requires authentication."""
    client.cookies.clear()
    auth_rate_limiter.reset()
    response = client.delete(
        "/api/v1/conversations/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 401, response.text


def test_conversation_get_requires_auth():
    """GET /api/v1/conversations/{id} requires authentication."""
    client.cookies.clear()
    auth_rate_limiter.reset()
    response = client.get(
        "/api/v1/conversations/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 401, response.text


def _create_dataset_and_conversation(
    c: TestClient, dataset_name: str = "analysis_data.csv"
) -> tuple[str, str]:
    """Helper: register user, upload CSV, create conversation.
    Returns (user_email, dataset_id, conversation_id)."""
    c = _register_and_login(f"analysis_flow_{uuid.uuid4().hex[:8]}@example.com")
    dataset_id = _upload_csv(c, name=dataset_name)
    conv_id = _create_conversation(c, dataset_id, "Analysis Test")
    return c, dataset_id, conv_id


def _insert_analysis_run(
    db: Session, conversation_id: uuid.UUID, user_id: uuid.UUID, status: str = "completed"
) -> uuid.UUID:
    """Insert an AnalysisRun directly into the database and return its ID."""
    run_id = uuid.uuid4()
    run = AnalysisRun(
        id=run_id,
        conversation_id=conversation_id,
        user_message_id=None,
        status=status,
        question="What is the average age?",
        attempt_count=1,
        model_name="gemini-2.5-flash",
        final_answer="The average age is 27.5.",
        verification_status="verified",
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        duration_ms=1500,
        error_code=None,
        error_message=None,
    )
    db.add(run)
    db.flush()
    return run_id


def _insert_execution_log(
    db: Session, analysis_run_id: uuid.UUID, attempt_number: int = 1
) -> None:
    """Insert an ExecutionLog for the given analysis run."""
    log = ExecutionLog(
        id=uuid.uuid4(),
        analysis_run_id=analysis_run_id,
        attempt_number=attempt_number,
        code_hash="abc123def456",
        generated_code="result = df.groupby('city')['age'].mean()",
        stdout="city,age\nNYC,30.0\nLA,25.0\n",
        stderr=None,
        exit_code=0,
        execution_status="success",
        duration_ms=1200,
    )
    db.add(log)
    db.flush()


def _insert_verification_result(
    db: Session, analysis_run_id: uuid.UUID
) -> None:
    """Insert a VerificationResult for the given analysis run."""
    result = VerificationResult(
        id=uuid.uuid4(),
        analysis_run_id=analysis_run_id,
        metric_name="average_age",
        primary_method="sandbox",
        independent_method="duckdb",
        primary_value_json={"average_age": 27.5},
        independent_value_json={"average_age": 27.5},
        comparison_status="verified",
        tolerance_json={"relative_tolerance": 0.05},
        explanation="Primary and independent methods agree.",
    )
    db.add(result)
    db.flush()


def test_analysis_run_success():
    """GET /api/v1/analysis/{run_id} returns analysis metadata."""
    c = _register_and_login("analysis_success@example.com")
    dataset_id = _upload_csv(c)
    conv_id = _create_conversation(c, dataset_id)

    # Insert an AnalysisRun directly into the database
    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        run_id = _insert_analysis_run(session, conv_id, c.cookies.get("access_token"))
        session.commit()
    finally:
        session.close()
        connection.close()

    response = c.get(f"/api/v1/analysis/{run_id}")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["run_id"] == str(run_id)
    assert data["conversation_id"] == conv_id
    assert data["status"] == "completed"
    assert data["question"] == "What is the average age?"
    assert data["answer"] == "The average age is 27.5."
    assert data["verification_status"] == "verified"


def test_analysis_run_code_success():
    """GET /api/v1/analysis/{run_id}/code returns generated code."""
    c = _register_and_login("analysis_code_success@example.com")
    dataset_id = _upload_csv(c)
    conv_id = _create_conversation(c, dataset_id)

    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        run_id = _insert_analysis_run(session, conv_id, c.cookies.get("access_token"))
        _insert_execution_log(session, run_id)
        session.commit()
    finally:
        session.close()
        connection.close()

    response = c.get(f"/api/v1/analysis/{run_id}/code")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["run_id"] == str(run_id)
    assert data["generated_code"] is not None
    assert "groupby" in data["generated_code"].lower() or "df.groupby" in data["generated_code"]
    assert data["execution_status"] == "success"
    assert data["exit_code"] == 0


def test_analysis_verification_success():
    """GET /api/v1/analysis/{run_id}/verification returns verification result."""
    c = _register_and_login("analysis_ver_success@example.com")
    dataset_id = _upload_csv(c)
    conv_id = _create_conversation(c, dataset_id)

    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        run_id = _insert_analysis_run(session, conv_id, c.cookies.get("access_token"))
        _insert_verification_result(session, run_id)
        session.commit()
    finally:
        session.close()
        connection.close()

    response = c.get(f"/api/v1/analysis/{run_id}/verification")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["run_id"] == str(run_id)
    assert data["comparison_status"] == "verified"
    assert data["metric_name"] == "average_age"


def test_analysis_run_ownership():
    """Users cannot access another user's analysis runs."""
    c1 = _register_and_login("analysis_owner@example.com")
    dataset_id = _upload_csv(c1)
    conv_id = _create_conversation(c1, dataset_id)

    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        run_id = _insert_analysis_run(session, conv_id, c1.cookies.get("access_token"))
        session.commit()
    finally:
        session.close()
        connection.close()

    # Different user tries to access
    c2 = _register_and_login("analysis_other@example.com")
    response = c2.get(f"/api/v1/analysis/{run_id}")
    assert response.status_code == 404, response.text


def test_analysis_code_ownership():
    """Users cannot access another user's analysis code."""
    c1 = _register_and_login("analysis_code_owner@example.com")
    dataset_id = _upload_csv(c1)
    conv_id = _create_conversation(c1, dataset_id)

    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        run_id = _insert_analysis_run(session, conv_id, c1.cookies.get("access_token"))
        _insert_execution_log(session, run_id)
        session.commit()
    finally:
        session.close()
        connection.close()

    c2 = _register_and_login("analysis_code_other@example.com")
    response = c2.get(f"/api/v1/analysis/{run_id}/code")
    assert response.status_code == 404, response.text


def test_analysis_verification_ownership():
    """Users cannot access another user's verification result."""
    c1 = _register_and_login("analysis_ver_owner@example.com")
    dataset_id = _upload_csv(c1)
    conv_id = _create_conversation(c1, dataset_id)

    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        run_id = _insert_analysis_run(session, conv_id, c1.cookies.get("access_token"))
        _insert_verification_result(session, run_id)
        session.commit()
    finally:
        session.close()
        connection.close()

    c2 = _register_and_login("analysis_ver_other@example.com")
    response = c2.get(f"/api/v1/analysis/{run_id}/verification")
    assert response.status_code == 404, response.text


class _FakeOrchestrator:
    """Stand-in orchestrator that returns a pre-built response.

    Lets the API-level test assert the route serializes the structured
    result fields (table / chart / method details / verification) without
    running the real planner, model, or Docker sandbox.
    """

    def __init__(self, response: AnalysisRunResponse) -> None:
        self._response = response

    async def run_analysis(self, **kwargs) -> AnalysisRunResponse:
        return self._response


def test_analyze_returns_structured_result():
    """POST /analyze surfaces table, chart, method details and verification."""
    c = _register_and_login("analysis_analyze@example.com")
    dataset_id = _upload_csv(c)
    conv_id = _create_conversation(c, dataset_id)

    run_id = str(uuid.uuid4())
    fake_response = AnalysisRunResponse(
        run_id=run_id,
        status="completed",
        answer="Total revenue by city is shown below.",
        verification_status="verified",
        error_message=None,
        attempt_count=1,
        conversation_id=conv_id,
        table=TableData(
            columns=["city", "revenue"],
            rows=[["NYC", "400.0"], ["LA", "250.0"]],
            truncated=False,
        ),
        chart_spec=ChartSpec(
            chart_type="bar",
            title="Revenue by city",
            x_column="city",
            y_column="revenue",
            data=[
                {"city": "NYC", "revenue": 400.0},
                {"city": "LA", "revenue": 250.0},
            ],
        ),
        method_details=MethodDetails(
            intent="aggregate",
            understood_question="Total revenue by city",
            assumptions=["revenue is summed per city"],
            required_columns=["city", "revenue"],
            steps=["Group by city", "Sum revenue"],
            limitations=[],
        ),
        verification=VerificationDetails(
            metric_name="revenue_by_city",
            primary_value={"city": "NYC", "revenue": 400.0},
            independent_value={"city": "NYC", "revenue": 400.0},
            comparison_status="verified",
            explanation="Primary and independent methods agree.",
        ),
    )

    app.dependency_overrides[get_orchestrator] = lambda: _FakeOrchestrator(
        fake_response
    )
    try:
        response = c.post(
            f"/api/v1/conversations/{conv_id}/analyze",
            json={"role": "user", "content": "What is total revenue by city?"},
        )
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["run_id"] == run_id
    assert data["status"] == "completed"
    assert data["assistant_message_id"]

    assert data["table"] == {
        "columns": ["city", "revenue"],
        "rows": [["NYC", "400.0"], ["LA", "250.0"]],
        "truncated": False,
    }
    assert data["chart_spec"]["chart_type"] == "bar"
    assert data["chart_spec"]["title"] == "Revenue by city"
    assert data["method_details"]["intent"] == "aggregate"
    assert data["method_details"]["required_columns"] == ["city", "revenue"]
    assert data["verification"]["comparison_status"] == "verified"
    assert data["verification"]["metric_name"] == "revenue_by_city"

    # Fetching messages after analysis must deserialize stored metadata_json
    messages_resp = c.get(f"/api/v1/conversations/{conv_id}/messages")
    assert messages_resp.status_code == 200, messages_resp.text
    messages = messages_resp.json()
    assert len(messages) == 2
    assert messages[1]["role"] == "assistant"
    assert messages[1]["metadata_json"] == {
        "run_id": run_id,
        "status": "completed",
        "verification_status": "verified",
    }


def test_analyze_forces_user_message_role():
    """POST /analyze stores the triggering message as role=user even if not sent as user."""
    c = _register_and_login("analysis_force_role@example.com")
    dataset_id = _upload_csv(c)
    conv_id = _create_conversation(c, dataset_id)

    run_id = str(uuid.uuid4())
    fake_response = AnalysisRunResponse(
        run_id=run_id,
        status="completed",
        answer="Done.",
        verification_status="verified",
        error_message=None,
        attempt_count=1,
        conversation_id=conv_id,
    )
    app.dependency_overrides[get_orchestrator] = lambda: _FakeOrchestrator(
        fake_response
    )
    try:
        response = c.post(
            f"/api/v1/conversations/{conv_id}/analyze",
            json={"role": "assistant", "content": "What is average age?"},
        )
    finally:
        app.dependency_overrides.pop(get_orchestrator, None)

    assert response.status_code == 200, response.text
    messages_resp = c.get(f"/api/v1/conversations/{conv_id}/messages")
    assert messages_resp.status_code == 200, messages_resp.text
    messages = messages_resp.json()
    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "What is average age?"
    assert messages[1]["role"] == "assistant"


