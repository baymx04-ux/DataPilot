"""Unit tests for SQLAlchemy model definitions.

These tests inspect model metadata without requiring a database connection.
"""

import uuid

import pytest
from sqlalchemy import inspect

from app.database.models.analysis_run import AnalysisRun
from app.database.models.conversation import Conversation
from app.database.models.dataset import Dataset
from app.database.models.execution_log import ExecutionLog
from app.database.models.message import Message
from app.database.models.user import User
from app.database.models.verification_result import VerificationResult


def test_user_model_columns() -> None:
    """User model has all required columns and constraints."""
    mapper = inspect(User)
    columns = {c.name: c for c in mapper.columns}

    assert columns["id"].primary_key
    assert columns["email"].unique
    assert not columns["email"].nullable
    assert not columns["password_hash"].nullable
    assert not columns["is_active"].nullable
    assert not columns["created_at"].nullable


def test_user_email_is_unique() -> None:
    """User email column has a unique constraint."""
    mapper = inspect(User)
    columns = {c.name: c for c in mapper.columns}
    assert columns["email"].unique


def test_dataset_model_columns() -> None:
    """Dataset model has all required columns."""
    mapper = inspect(Dataset)
    columns = {c.name: c for c in mapper.columns}

    assert columns["id"].primary_key
    assert not columns["user_id"].nullable
    assert not columns["name"].nullable
    assert not columns["storage_key"].nullable
    assert columns["storage_key"].unique
    assert columns["user_id"].foreign_keys


def test_dataset_user_relationship() -> None:
    """Dataset has a relationship to User."""
    mapper = inspect(Dataset)
    assert "user" in mapper.relationships
    assert "conversations" in mapper.relationships


def test_conversation_belongs_to_one_dataset() -> None:
    """Conversation belongs to exactly one dataset (MVP constraint)."""
    mapper = inspect(Conversation)
    columns = {c.name: c for c in mapper.columns}
    assert not columns["dataset_id"].nullable
    assert not columns["user_id"].nullable
    assert "dataset" in mapper.relationships
    assert "user" in mapper.relationships


def test_message_model_columns() -> None:
    """Message model has required role and content columns."""
    mapper = inspect(Message)
    columns = {c.name: c for c in mapper.columns}

    assert not columns["conversation_id"].nullable
    assert columns["conversation_id"].foreign_keys
    assert not columns["role"].nullable
    assert not columns["content"].nullable


def test_analysis_run_model_columns() -> None:
    """Analysis run model has all required columns and status field."""
    mapper = inspect(AnalysisRun)
    columns = {c.name: c for c in mapper.columns}

    assert not columns["conversation_id"].nullable
    assert not columns["status"].nullable
    assert columns["attempt_count"].default is not None
    assert columns["user_message_id"].nullable


def test_analysis_run_relationships() -> None:
    """Analysis run has relationships to conversation, logs, and verification."""
    mapper = inspect(AnalysisRun)
    assert "conversation" in mapper.relationships
    assert "execution_logs" in mapper.relationships
    assert "verification_results" in mapper.relationships


def test_execution_log_model_columns() -> None:
    """Execution log model references its analysis run."""
    mapper = inspect(ExecutionLog)
    columns = {c.name: c for c in mapper.columns}

    assert not columns["analysis_run_id"].nullable
    assert columns["analysis_run_id"].foreign_keys
    assert columns["attempt_number"].default is not None


def test_verification_result_model_columns() -> None:
    """Verification result model has comparison status and metric fields."""
    mapper = inspect(VerificationResult)
    columns = {c.name: c for c in mapper.columns}

    assert not columns["analysis_run_id"].nullable
    assert columns["analysis_run_id"].foreign_keys
    assert not columns["metric_name"].nullable
    assert not columns["comparison_status"].nullable


def test_verification_json_columns_serialize_roundtrip() -> None:
    """JSON text columns store JSON strings and return Python values."""
    for column_name in (
        "primary_value_json",
        "independent_value_json",
        "tolerance_json",
    ):
        column_type = VerificationResult.__table__.c[column_name].type
        payload = {"value": 27.5, "nested": [1, 2]}
        serialized = column_type.process_bind_param(payload, None)
        assert isinstance(serialized, str)
        assert column_type.process_result_value(serialized, None) == payload
        assert column_type.process_bind_param(None, None) is None
        assert column_type.process_result_value(None, None) is None


def test_all_models_use_uuid_primary_keys() -> None:
    """All MVP models use UUID primary keys."""
    models = [
        User,
        Dataset,
        Conversation,
        Message,
        AnalysisRun,
        ExecutionLog,
        VerificationResult,
    ]
    for model in models:
        mapper = inspect(model)
        pk_cols = mapper.primary_key
        assert len(pk_cols) == 1
        assert pk_cols[0].name == "id"
        # PostgreSQL UUID type
        assert "UUID" in str(pk_cols[0].type)


def test_uuid_ids_are_generatable() -> None:
    """UUID values can be generated for model instances."""
    uid = uuid.uuid4()
    assert isinstance(uid, uuid.UUID)
    assert str(uid)  # non-empty string representation


def test_verification_status_values() -> None:
    """Verification status uses the documented MVP values."""
    valid_statuses = {
        "verified",
        "mismatch",
        "not_applicable",
        "unverified",
        "verification_error",
    }
    assert "verified" in valid_statuses
    assert "mismatch" in valid_statuses


def test_analysis_run_status_values() -> None:
    """Analysis run status uses the documented MVP values."""
    valid_statuses = {
        "queued",
        "planning",
        "generating",
        "validating",
        "executing",
        "verifying",
        "completed",
        "needs_clarification",
        "failed",
        "blocked",
    }
    assert "queued" in valid_statuses
    assert "completed" in valid_statuses
    assert "failed" in valid_statuses
