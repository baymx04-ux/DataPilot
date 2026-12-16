"""Integration tests for CSV dataset upload."""

import json
import uuid

from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.core.rate_limit import auth_rate_limiter
from app.database.models.dataset import Dataset
from app.database.session import SessionLocal, engine
from app.main import app
from app.services.datasets import service as dataset_service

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


def _register_and_login(email: str = "uploader@example.com") -> TestClient:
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


def test_upload_valid_csv():
    """POST /api/v1/datasets accepts a valid CSV and returns metadata."""
    c = _register_and_login("valid@example.com")
    csv_content = b"name,age,city\nAlice,30,NYC\nBob,25,LA\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["name"] == "data.csv"
    assert data["original_filename"] == "data.csv"
    assert data["row_count"] == 2
    assert data["column_count"] == 3
    assert data["status"] == "uploaded"
    assert data["sha256"] is not None
    assert data["storage_key"] is not None
    assert ".csv" in data["storage_key"]


def test_upload_csv_with_bom():
    """UTF-8 BOM is handled correctly."""
    c = _register_and_login("bom@example.com")
    csv_content = b"\xef\xbb\xbfname,age\nAlice,30\n"  # UTF-8 BOM
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("bom.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["row_count"] == 1
    assert data["column_count"] == 2


def test_upload_rejects_non_csv_extension():
    """Files without .csv extension are rejected."""
    c = _register_and_login("ext@example.com")
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("data.txt", b"name,age\n", "text/plain")},
    )
    assert response.status_code == 400, response.text
    assert "CSV" in response.json()["detail"]


def test_upload_rejects_empty_file():
    """Empty files are rejected."""
    c = _register_and_login("empty@example.com")
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert response.status_code == 400, response.text


def test_upload_rejects_unsupported_encoding():
    """Non-UTF-8 encodings are rejected with a clear error."""
    c = _register_and_login("enc@example.com")
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("latin.csv", b"name,age\n\xff\xfe", "text/csv")},
    )
    assert response.status_code == 400, response.text


def test_upload_rejects_empty_header():
    """CSV with empty header name is rejected."""
    c = _register_and_login("header@example.com")
    csv_content = b"name,,age\nAlice,30,NYC\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("bad_header.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 400, response.text
    assert "header" in response.json()["detail"].lower()


def test_upload_rejects_duplicate_headers():
    """CSV with duplicate column names is rejected."""
    c = _register_and_login("dup@example.com")
    csv_content = b"name,name,age\nAlice,30,NYC\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("dup_header.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 400, response.text
    assert "duplicate" in response.json()["detail"].lower()


def test_upload_rejects_malformed_row():
    """Rows with wrong column count are rejected."""
    c = _register_and_login("malformed@example.com")
    csv_content = b"name,age\nAlice,30,NYC\nBob,25\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("malformed.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 400, response.text


def test_upload_rejects_oversized_file():
    """Files exceeding MAX_UPLOAD_SIZE_MB are rejected."""
    c = _register_and_login("oversized@example.com")
    # Create content larger than 25 MB
    big_content = b"a,b\n" + (b"x,y\n" * (30 * 1024 * 1024 // 4))
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("big.csv", big_content, "text/csv")},
    )
    assert response.status_code == 400, response.text


def test_upload_requires_authentication():
    """Unauthenticated uploads are rejected."""
    client.cookies.clear()
    response = client.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "text/csv")},
    )
    assert response.status_code == 401, response.text


def test_user_owns_uploaded_dataset():
    """Uploaded dataset is associated with the authenticated user."""
    c = _register_and_login("owner@example.com")
    csv_content = b"name,age\nAlice,30\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["id"] is not None


def test_storage_key_is_server_generated():
    """Storage key is a UUID, not the original filename."""
    c = _register_and_login("key@example.com")
    csv_content = b"name,age\nAlice,30\n"
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("../../etc/passwd.csv", csv_content, "text/csv")},
    )
    assert response.status_code == 201, response.text
    data = response.json()
    # storage_key should not contain path traversal or original name
    assert "/" not in data["storage_key"]
    assert ".." not in data["storage_key"]
    assert data["storage_key"] != "../../etc/passwd.csv"


def test_list_datasets_empty():
    """GET /api/v1/datasets returns empty list when no datasets exist."""
    c = _register_and_login("list_empty@example.com")
    response = c.get("/api/v1/datasets")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0
    assert data["page"] == 1
    assert data["page_size"] == 20


def test_list_datasets_pagination():
    """GET /api/v1/datasets paginates and respects page_size bounds."""
    c = _register_and_login("list_pag@example.com")
    for i in range(5):
        csv_content = b"name,age\nAlice,%d\n" % i
        c.post(
            "/api/v1/datasets",
            files={"file": (f"data{i}.csv", csv_content, "text/csv")},
        )

    response = c.get("/api/v1/datasets?page=1&page_size=2")
    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data["items"]) == 2
    assert data["total"] == 5
    assert data["page"] == 1
    assert data["page_size"] == 2

    # page_size is capped at 100 by FastAPI validation; values > 100 are rejected
    response = c.get("/api/v1/datasets?page_size=999")
    assert response.status_code == 422, response.text


def test_list_datasets_ownership():
    """Users only see their own datasets."""
    c1 = _register_and_login("list_owner@example.com")
    c1.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "text/csv")},
    )

    c2 = _register_and_login("list_other@example.com")
    response = c2.get("/api/v1/datasets")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


def test_list_datasets_requires_auth():
    """GET /api/v1/datasets requires authentication."""
    client.cookies.clear()
    response = client.get("/api/v1/datasets")
    assert response.status_code == 401, response.text


def test_get_dataset_detail():
    """GET /api/v1/datasets/{id} returns dataset metadata."""
    c = _register_and_login("detail@example.com")
    upload_resp = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\nBob,25\n", "text/csv")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]

    response = c.get(f"/api/v1/datasets/{dataset_id}")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["id"] == dataset_id
    assert data["name"] == "data.csv"
    assert data["row_count"] == 2
    assert data["column_count"] == 2
    assert data["sha256"] is not None


def test_get_dataset_detail_not_found():
    """GET /api/v1/datasets/{id} returns 404 for unknown dataset."""
    c = _register_and_login("detail_notfound@example.com")
    response = c.get(
        "/api/v1/datasets/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404, response.text


def test_get_dataset_detail_ownership():
    """Users cannot access another user's dataset detail."""
    c1 = _register_and_login("detail_owner@example.com")
    upload_resp = c1.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    c2 = _register_and_login("detail_other@example.com")
    response = c2.get(f"/api/v1/datasets/{dataset_id}")
    assert response.status_code == 404, response.text


def test_preview_dataset():
    """GET /api/v1/datasets/{id}/preview returns bounded rows."""
    c = _register_and_login("preview@example.com")
    csv_content = b"name,age,city\nAlice,30,NYC\nBob,25,LA\nCarol,40,CHI\nDave,35,BOS\n"
    upload_resp = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", csv_content, "text/csv")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]

    response = c.get(f"/api/v1/datasets/{dataset_id}/preview?page=1&page_size=2")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["columns"] == ["name", "age", "city"]
    assert len(data["rows"]) == 2
    assert data["total_rows"] == 4
    assert data["page"] == 1
    assert data["page_size"] == 2


def test_preview_dataset_pagination():
    """Preview supports paginated rows."""
    c = _register_and_login("preview_pag@example.com")
    rows = b"name,age\n" + b"\n".join(
        f"Person{i},{i % 100}".encode() for i in range(120)
    ) + b"\n"
    upload_resp = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", rows, "text/csv")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]

    response = c.get(f"/api/v1/datasets/{dataset_id}/preview?page=3&page_size=10")
    assert response.status_code == 200, response.text
    data = response.json()
    assert len(data["rows"]) == 10
    assert data["total_rows"] == 120
    assert data["page"] == 3
    assert data["page_size"] == 10


def test_preview_dataset_not_found():
    """GET /api/v1/datasets/{id}/preview returns 404 for unknown dataset."""
    c = _register_and_login("preview_notfound@example.com")
    response = c.get(
        "/api/v1/datasets/00000000-0000-0000-0000-000000000000/preview"
    )
    assert response.status_code == 404, response.text


def test_get_dataset_profile():
    """GET /api/v1/datasets/{id}/profile returns stored schema/profile."""
    c = _register_and_login("profile@example.com")
    upload_resp = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "text/csv")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]

    response = c.get(f"/api/v1/datasets/{dataset_id}/profile")
    assert response.status_code == 200, response.text
    data = response.json()
    assert "schema" in data
    assert "profile" in data


def test_delete_dataset():
    """DELETE /api/v1/datasets/{id} removes the dataset and file."""
    c = _register_and_login("delete@example.com")
    upload_resp = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "text/csv")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]
    storage_key = upload_resp.json()["storage_key"]

    response = c.delete(f"/api/v1/datasets/{dataset_id}")
    assert response.status_code == 204, response.text

    # Dataset should no longer be accessible
    get_resp = c.get(f"/api/v1/datasets/{dataset_id}")
    assert get_resp.status_code == 404, get_resp.text

    # List should be empty
    list_resp = c.get("/api/v1/datasets")
    assert list_resp.status_code == 200, list_resp.text
    assert list_resp.json()["total"] == 0


def test_delete_dataset_not_found():
    """DELETE /api/v1/datasets/{id} returns 404 for unknown dataset."""
    c = _register_and_login("delete_notfound@example.com")
    response = c.delete(
        "/api/v1/datasets/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404, response.text


def test_delete_dataset_ownership():
    """Users cannot delete another user's dataset."""
    c1 = _register_and_login("delete_owner@example.com")
    upload_resp = c1.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "text/csv")},
    )
    dataset_id = upload_resp.json()["id"]

    c2 = _register_and_login("delete_other@example.com")
    response = c2.delete(f"/api/v1/datasets/{dataset_id}")
    assert response.status_code == 404, response.text

    # Owner's dataset should still exist
    get_resp = c1.get(f"/api/v1/datasets/{dataset_id}")
    assert get_resp.status_code == 200, get_resp.text


def test_delete_dataset_requires_auth():
    """DELETE /api/v1/datasets/{id} requires authentication."""
    client.cookies.clear()
    response = client.delete(
        "/api/v1/datasets/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 401, response.text


def test_upload_accepts_csv_content_type_parameters_and_variants():
    """Content-Type parameters and common CSV media types are accepted."""
    c = _register_and_login("ctype@example.com")
    for media_type in (
        "text/csv; charset=utf-8",
        "application/vnd.ms-excel",
        "application/octet-stream",
    ):
        response = c.post(
            "/api/v1/datasets",
            files={"file": ("data.csv", b"name,age\nAlice,30\n", media_type)},
        )
        assert response.status_code == 201, (media_type, response.text)
        assert response.json()["content_type"] in {
            "text/csv",
            "application/vnd.ms-excel",
            "application/octet-stream",
        }


def test_upload_rejects_non_csv_content_type():
    """Explicit non-CSV media types are rejected before parsing."""
    c = _register_and_login("badctype@example.com")
    response = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "application/pdf")},
    )
    assert response.status_code == 400, response.text
    assert "CSV" in response.json()["detail"]


def test_dataset_profile_returns_enriched_statistics():
    """GET /profile returns enriched column statistics."""
    c = _register_and_login("profile_stats@example.com")
    upload_resp = c.post(
        "/api/v1/datasets",
        files={
            "file": (
                "data.csv",
                b"name,age,city\nAlice,30,NYC\nBob,,LA\nCarol,40,NYC\n",
                "text/csv",
            )
        },
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]

    response = c.get(f"/api/v1/datasets/{dataset_id}/profile")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["schema"] == {"name": "text", "age": "integer", "city": "text"}
    profile = data["profile"]
    assert profile["row_count"] == 3
    assert profile["duplicate_row_count"] == 0
    assert profile["columns"]["age"]["missing_count"] == 1
    assert profile["columns"]["age"]["missing_percentage"] == 33.33
    assert profile["columns"]["age"]["numeric_summary"]["mean"] == 35.0
    assert profile["columns"]["city"]["categorical_summary"]["top_values"][0] == {
        "value": "NYC",
        "count": 2,
    }


def test_dataset_profile_refreshes_legacy_profile():
    """GET /profile recomputes enriched stats for legacy profile JSON."""
    c = _register_and_login("profile_legacy@example.com")
    upload_resp = c.post(
        "/api/v1/datasets",
        files={
            "file": (
                "legacy.csv",
                b"name,age\nAlice,30\nBob,25\n",
                "text/csv",
            )
        },
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]

    connection = engine.connect()
    session = SessionLocal(bind=connection)
    try:
        dataset = (
            session.query(Dataset).filter(Dataset.id == uuid.UUID(dataset_id)).first()
        )
        assert dataset is not None
        dataset.profile_json = json.dumps({"name": ["Alice"], "age": ["30"]})
        session.commit()
    finally:
        session.close()
        connection.close()

    response = c.get(f"/api/v1/datasets/{dataset_id}/profile")
    assert response.status_code == 200, response.text
    profile = response.json()["profile"]
    assert profile["row_count"] == 2
    assert profile["columns"]["age"]["inferred_type"] == "integer"
    assert profile["columns"]["age"]["numeric_summary"]["mean"] == 27.5


def test_delete_dataset_removes_physical_file():
    """DELETE /datasets/{id} removes the stored CSV file after commit."""
    c = _register_and_login("delete_file@example.com")
    upload_resp = c.post(
        "/api/v1/datasets",
        files={"file": ("data.csv", b"name,age\nAlice,30\n", "text/csv")},
    )
    assert upload_resp.status_code == 201, upload_resp.text
    dataset_id = upload_resp.json()["id"]
    storage_key = upload_resp.json()["storage_key"]
    path = dataset_service.resolve_storage_path(storage_key)
    assert path.exists()

    response = c.delete(f"/api/v1/datasets/{dataset_id}")
    assert response.status_code == 204, response.text
    assert not path.exists()
