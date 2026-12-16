"""Unit tests for dataset CSV processing, profile extraction, and cleanup."""

import json
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.database.models.dataset import Dataset
from app.services.datasets import service


def test_compute_schema_and_profile_enriched_stats() -> None:
    headers = ["name", "age", "city"]
    rows = [
        ["Alice", "30", "NYC"],
        ["Bob", "", "LA"],
        ["Alice", "30", "NYC"],
        ["Carol", "40", "LA"],
    ]
    schema, profile = service.compute_schema_and_profile(headers, rows)

    assert schema == {"name": "text", "age": "integer", "city": "text"}
    assert profile["row_count"] == 4
    assert profile["column_count"] == 3
    assert profile["duplicate_row_count"] == 1

    name_stats = profile["columns"]["name"]
    assert name_stats["inferred_type"] == "text"
    assert name_stats["missing_count"] == 0
    assert name_stats["unique_count"] == 3
    assert name_stats["samples"] == ["Alice", "Bob", "Carol"]
    assert name_stats["categorical_summary"]["top_values"][0] == {
        "value": "Alice",
        "count": 2,
    }
    assert name_stats["numeric_summary"] is None

    age_stats = profile["columns"]["age"]
    assert age_stats["missing_count"] == 1
    assert age_stats["missing_percentage"] == 25.0
    assert age_stats["unique_count"] == 2
    assert age_stats["numeric_summary"] == {
        "min": 30.0,
        "max": 40.0,
        "mean": 33.333333,
        "median": 30.0,
    }


def test_compute_schema_and_profile_bounds_samples() -> None:
    headers = ["val"]
    rows = [[f"v{i}"] for i in range(20)]
    _, profile = service.compute_schema_and_profile(
        headers, rows, max_samples=3, max_sample_chars=2
    )
    samples = profile["columns"]["val"]["samples"]
    assert samples == ["v0", "v1", "v2"]


def test_extract_sample_values_enriched_and_legacy() -> None:
    enriched = {
        "row_count": 1,
        "columns": {
            "name": {"samples": ["Alice", "Bob"]},
            "age": {"samples": [30]},
        },
    }
    assert service.extract_sample_values(enriched) == {
        "name": ["Alice", "Bob"],
        "age": ["30"],
    }

    legacy_list = {"name": ["Alice"], "city": ["NYC"]}
    assert service.extract_sample_values(json.dumps(legacy_list)) == legacy_list

    legacy_option_a = {"name": {"samples": ["Alice"]}}
    assert service.extract_sample_values(legacy_option_a) == {"name": ["Alice"]}

    legacy_option_b = {"name": ["Alice"]}
    assert service.extract_sample_values(json.dumps(legacy_option_b)) == legacy_option_b

    assert service.extract_sample_values(None) == {}


def test_profile_needs_refresh_detects_enriched_vs_legacy() -> None:
    schema, profile = service.compute_schema_and_profile(
        ["name", "age"], [["Alice", "30"]]
    )
    current = Dataset(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        name="data.csv",
        storage_key="key.csv",
        original_filename="data.csv",
        schema_json=json.dumps(schema),
        profile_json=json.dumps(profile),
    )
    assert service.profile_needs_refresh(current) is False

    legacy = Dataset(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        name="data.csv",
        storage_key="key.csv",
        original_filename="data.csv",
        schema_json=json.dumps(schema),
        profile_json=json.dumps({"name": ["Alice"], "age": ["30"]}),
    )
    assert service.profile_needs_refresh(legacy) is True

    missing = Dataset(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        name="data.csv",
        storage_key="key.csv",
        original_filename="data.csv",
        schema_json=None,
        profile_json=None,
    )
    assert service.profile_needs_refresh(missing) is True


def test_ensure_dataset_profile_refreshes_legacy_profile(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(service.settings, "UPLOAD_DIR", str(tmp_path))
    storage_key = f"{uuid.uuid4()}.csv"
    (tmp_path / storage_key).write_text(
        "name,age\nAlice,30\nBob,\n", encoding="utf-8"
    )
    dataset = Dataset(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        name="legacy.csv",
        storage_key=storage_key,
        original_filename="legacy.csv",
        schema_json=json.dumps({"name": "text", "age": "integer"}),
        profile_json=json.dumps({"name": ["Alice"], "age": ["30"]}),
    )
    db = MagicMock()

    schema, profile = service.ensure_dataset_profile(db, dataset)

    assert schema == {"name": "text", "age": "integer"}
    assert profile["row_count"] == 2
    assert profile["columns"]["age"]["missing_count"] == 1
    assert profile["columns"]["age"]["numeric_summary"]["mean"] == 30.0
    assert json.loads(dataset.profile_json) == profile
    db.flush.assert_called_once()


def test_process_upload_cleans_orphan_on_persist_failure(monkeypatch) -> None:
    stored = {}
    removed = []

    def fake_store(contents, storage_key):
        stored[storage_key] = contents
        return None

    def fake_remove(storage_key):
        removed.append(storage_key)
        stored.pop(storage_key, None)

    def failing_create(*args, **kwargs):
        raise RuntimeError("database error")

    monkeypatch.setattr(service, "store_file", fake_store)
    monkeypatch.setattr(service, "remove_file", fake_remove)
    monkeypatch.setattr(service, "create_dataset_record", failing_create)

    with pytest.raises(RuntimeError):
        service.process_upload(
            MagicMock(),
            uuid.uuid4(),
            filename="data.csv",
            contents=b"name,age\nAlice,30\n",
            content_type="text/csv",
        )

    assert len(removed) == 1
    assert stored == {}


def test_delete_dataset_leaves_storage_removal_to_route() -> None:
    dataset = SimpleNamespace(id=uuid.uuid4(), storage_key="abc.csv")
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = dataset

    with patch.object(service, "remove_file") as remove_mock:
        deleted = service.delete_dataset(
            db, uuid.uuid4(), dataset.id
        )

    assert deleted is dataset
    db.delete.assert_called_once_with(dataset)
    db.flush.assert_called_once()
    remove_mock.assert_not_called()


def test_upload_route_removes_file_when_commit_fails(monkeypatch) -> None:
    from datetime import datetime, timezone
    import io

    from fastapi import HTTPException

    from app.api.routes import datasets as routes

    storage_key = f"{uuid.uuid4()}.csv"
    fake_dataset = SimpleNamespace(
        id=uuid.uuid4(),
        name="data.csv",
        storage_key=storage_key,
        original_filename="data.csv",
        content_type="text/csv",
        file_size_bytes=18,
        sha256="abc",
        row_count=1,
        column_count=2,
        status="uploaded",
        created_at=datetime.now(timezone.utc),
    )
    fake_file = SimpleNamespace(
        file=io.BytesIO(b"name,age\nAlice,30\n"),
        filename="data.csv",
        content_type="text/csv; charset=utf-8",
    )
    db = MagicMock()
    db.commit.side_effect = RuntimeError("commit failed")
    user = SimpleNamespace(id=uuid.uuid4())

    monkeypatch.setattr(
        routes.service, "process_upload", lambda *a, **k: fake_dataset
    )
    with patch.object(routes.service, "remove_file") as remove_mock:
        with pytest.raises(HTTPException) as exc_info:
            routes.upload_dataset(
                current_user=user,
                file=fake_file,
                db=db,
                csrf_valid=None,
            )

    assert exc_info.value.status_code == 500
    db.rollback.assert_called_once()
    remove_mock.assert_called_once_with(storage_key)
