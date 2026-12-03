"""Pydantic schemas for dataset upload and responses."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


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


class DatasetPreviewResponse(BaseModel):
    columns: list[str]
    rows: list[list[str]]
    total_rows: int
    page: int
    page_size: int


class DatasetProfileResponse(BaseModel):
    schema: dict[str, Any] | None
    profile: dict[str, Any] | None


class ErrorResponse(BaseModel):
    detail: str
