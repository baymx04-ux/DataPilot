"""Pydantic schemas for dataset upload and responses."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field, field_validator


def _parse_json_dict(value: Any) -> dict[str, Any] | None:
    """Deserialize JSON text stored in PostgreSQL Text columns."""
    if value is None or isinstance(value, dict):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        try:
            parsed = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError("Value must be valid JSON") from exc
        if parsed is None:
            return None
        if not isinstance(parsed, dict):
            raise ValueError("Value must decode to a JSON object")
        return parsed
    raise ValueError("Value must be a dict, JSON string, or None")


class DatasetUploadResponse(BaseModel):
    id: str
    name: str
    storage_key: str
    original_filename: str
    content_type: str | None
    file_size_bytes: int | None
    sha256: str | None
    row_count: int | None
    column_count: int | None
    status: str
    created_at: str

    model_config = {"from_attributes": True}


class DatasetListItem(BaseModel):
    id: str
    name: str
    row_count: int | None
    column_count: int | None
    status: str
    created_at: str

    model_config = {"from_attributes": True}


class DatasetListResponse(BaseModel):
    items: list[DatasetListItem]
    total: int
    page: int
    page_size: int


class DatasetDetail(BaseModel):
    id: str
    name: str
    storage_key: str
    original_filename: str
    content_type: str | None
    file_size_bytes: int | None
    sha256: str | None
    row_count: int | None
    column_count: int | None
    schema_json: dict[str, Any] | None
    profile_json: dict[str, Any] | None
    status: str
    created_at: str

    model_config = {"from_attributes": True}

    @field_validator("schema_json", "profile_json", mode="before")
    @classmethod
    def _validate_json_dicts(cls, value: Any) -> dict[str, Any] | None:
        return _parse_json_dict(value)


class DatasetPreviewResponse(BaseModel):
    columns: list[str]
    rows: list[list[str]]
    total_rows: int
    page: int
    page_size: int


class DatasetProfileResponse(BaseModel):
    schema: dict[str, Any] | None
    profile: dict[str, Any] | None

    @field_validator("schema", "profile", mode="before")
    @classmethod
    def _validate_json_dicts(cls, value: Any) -> dict[str, Any] | None:
        return _parse_json_dict(value)


class ErrorResponse(BaseModel):
    detail: str
