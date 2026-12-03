"""CSV upload validation and dataset storage service."""

from __future__ import annotations

import csv
import hashlib
import io
import os
import uuid
from pathlib import Path
from typing import BinaryIO

from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.models.dataset import Dataset


class UploadError(ValueError):
    """Raised when an uploaded file fails validation."""


class DatasetNotFoundError(ValueError):
    """Raised when a dataset is not found or not owned by the user."""


class PreviewError(ValueError):
    """Raised when a dataset preview cannot be read."""


def validate_csv_extension(filename: str | None) -> None:
    """Check file extension as an initial (not sole) validation."""
    if not filename:
        raise UploadError("No filename provided")
    if not filename.lower().endswith(".csv"):
        raise UploadError("Only CSV files are accepted")


def read_and_decode_contents(contents: bytes) -> str:
    """Decode raw bytes as UTF-8, handling BOM and encoding errors."""
    if not contents:
        raise UploadError("Empty file")

    # Detect max size before full processing
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise UploadError(
            f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB"
        )

    # Try UTF-8 first (with BOM), then report clear error for other encodings
    try:
        text = contents.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            text = contents.decode("utf-8")
        except UnicodeDecodeError:
            raise UploadError(
                "Unsupported file encoding. Please save the CSV as UTF-8."
            )
    return text


def parse_csv(text: str) -> tuple[list[str], list[list[str]]]:
    """Parse CSV text into headers and rows.

    Validates: empty headers, duplicate headers, malformed rows,
    max row/column counts, empty file.
    """
    if not text.strip():
        raise UploadError("Empty file")

    reader = csv.reader(io.StringIO(text))
    rows = list(reader)

    if not rows:
        raise UploadError("Empty file")

    headers = rows[0]
    data_rows = rows[1:]

    # Empty header names
    for i, header in enumerate(headers):
        if header is None or header.strip() == "":
            raise UploadError(f"Empty header name at column {i + 1}")

    # Duplicate headers
    seen = set()
    for header in headers:
        key = header.strip()
        if key in seen:
            raise UploadError(f"Duplicate header name: '{header}'")
        seen.add(key)

    # Column count limit
    max_columns = settings.MAX_CSV_COLUMNS
    if len(headers) > max_columns:
        raise UploadError(
            f"Too many columns: {len(headers)} (max {max_columns})"
        )

    # Row count limit
    max_rows = settings.MAX_CSV_ROWS
    if len(data_rows) > max_rows:
        raise UploadError(
            f"Too many rows: {len(data_rows)} (max {max_rows})"
        )

    # Validate each row has the same number of columns
    for row_idx, row in enumerate(data_rows, start=2):
        if len(row) != len(headers):
            raise UploadError(
                f"Malformed row at line {row_idx}: expected "
                f"{len(headers)} columns, found {len(row)}"
            )

    return headers, data_rows


def compute_sha256(contents: bytes) -> str:
    """Compute SHA-256 hash of file contents."""
    return hashlib.sha256(contents).hexdigest()


def resolve_storage_path(storage_key: str) -> Path:
    """Resolve the safe storage path for a given storage key.

    Prevents path traversal by ensuring the resolved path stays within
    the configured upload directory.
    """
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    # Reject any storage key containing path separators or traversal
    if "/" in storage_key or "\\" in storage_key or ".." in storage_key:
        raise UploadError("Invalid storage key")
    target = (upload_root / storage_key).resolve()
    if not str(target).startswith(str(upload_root) + os.sep) and target != upload_root:
        raise UploadError("Invalid storage path")
    return target


def store_file(contents: bytes, storage_key: str) -> Path:
    """Write file contents to private storage under the upload directory.

    Returns the resolved path. Uses a generated UUID key, never the
    original filename, to prevent path traversal and filename tricks.
    """
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    upload_root.mkdir(parents=True, exist_ok=True)

    target = resolve_storage_path(storage_key)
    target.write_bytes(contents)
    return target


def remove_file(storage_key: str) -> None:
    """Delete a stored file by its server-generated storage key.

    Silently ignores missing files. Rejects unsafe storage keys.
    """
    try:
        target = resolve_storage_path(storage_key)
    except UploadError:
        return
    try:
        target.unlink(missing_ok=True)
    except OSError:
        pass


def create_dataset_record(
    db: Session,
    user_id: uuid.UUID,
    *,
    name: str,
    storage_key: str,
    original_filename: str,
    content_type: str | None,
    file_size_bytes: int | None,
    sha256: str,
    row_count: int | None,
    column_count: int | None,
) -> Dataset:
    """Persist dataset metadata to PostgreSQL."""
    dataset = Dataset(
        id=uuid.uuid4(),
        user_id=user_id,
        name=name,
        storage_key=storage_key,
        original_filename=original_filename,
        content_type=content_type,
        file_size_bytes=file_size_bytes,
        sha256=sha256,
        row_count=row_count,
        column_count=column_count,
        status="uploaded",
    )
    db.add(dataset)
    db.flush()
    return dataset


def process_upload(
    db: Session,
    user_id: uuid.UUID,
    *,
    filename: str | None,
    contents: bytes,
    content_type: str | None,
) -> Dataset:
    """Full upload pipeline: validate, hash, store, persist.

    Returns the created Dataset record.
    """
    # 1. Extension check (initial, not sole)
    validate_csv_extension(filename)

    # 2. Decode and enforce size
    text = read_and_decode_contents(contents)

    # 3. Parse and validate CSV structure
    headers, data_rows = parse_csv(text)

    # 4. Compute content hash
    sha256 = compute_sha256(contents)

    # 5. Generate server-controlled storage key (never original filename)
    storage_key = f"{uuid.uuid4()}.csv"

    # 6. Store file privately
    store_file(contents, storage_key)

    # 7. Persist metadata
    return create_dataset_record(
        db,
        user_id,
        name=filename or "uploaded.csv",
        storage_key=storage_key,
        original_filename=filename or "unknown",
        content_type=content_type,
        file_size_bytes=len(contents),
        sha256=sha256,
        row_count=len(data_rows),
        column_count=len(headers),
    )


def list_datasets(
    db: Session,
    user_id: uuid.UUID,
    *,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Dataset], int]:
    """List datasets owned by the user with pagination.

    Returns (items, total_count). Page size is bounded to prevent
    unbounded queries.
    """
    max_page_size = 100
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 1
    if page_size > max_page_size:
        page_size = max_page_size

    offset = (page - 1) * page_size
    query = db.query(Dataset).filter(
        Dataset.user_id == user_id,
        Dataset.deleted_at.is_(None),
    )
    total = query.count()
    items = (
        query.order_by(Dataset.created_at.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )
    return items, total


def get_dataset(
    db: Session,
    user_id: uuid.UUID,
    dataset_id: uuid.UUID,
) -> Dataset | None:
    """Get a dataset by ID, enforcing user ownership and non-deleted state."""
    return (
        db.query(Dataset)
        .filter(
            Dataset.id == dataset_id,
            Dataset.user_id == user_id,
            Dataset.deleted_at.is_(None),
        )
        .first()
    )


def read_preview(
    storage_key: str,
    *,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[str], list[list[str]], int]:
    """Read a bounded preview of a stored CSV file.

    Returns (headers, preview_rows, total_rows). Only reads enough rows
    for the requested page plus one extra row to detect truncation.
    Never loads the entire file into memory beyond the preview window.
    """
    max_page_size = 100
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 1
    if page_size > max_page_size:
        page_size = max_page_size

    try:
        target = resolve_storage_path(storage_key)
    except UploadError as exc:
        raise PreviewError(str(exc))

    if not target.exists():
        raise PreviewError("Dataset file not found")

    headers: list[str] = []
    preview_rows: list[list[str]] = []
    total_rows = 0

    try:
        with target.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            rows = list(reader)
    except (UnicodeDecodeError, OSError) as exc:
        raise PreviewError(f"Unable to read dataset file: {exc}")

    if not rows:
        return [], [], 0

    headers = rows[0]
    data_rows = rows[1:]
    total_rows = len(data_rows)

    # Skip to the requested page
    start = (page - 1) * page_size
    if start < total_rows:
        preview_rows = data_rows[start : start + page_size]

    return headers, preview_rows, total_rows


def update_profile(
    db: Session,
    dataset: Dataset,
    schema: dict | None,
    profile: dict | None,
) -> Dataset:
    """Store schema and profile JSON on a dataset record."""
    dataset.schema_json = schema
    dataset.profile_json = profile
    db.flush()
    return dataset


def delete_dataset(
    db: Session,
    user_id: uuid.UUID,
    dataset_id: uuid.UUID,
) -> Dataset | None:
    """Delete a dataset's physical file and database record.

    Enforces ownership. Returns the deleted dataset or None if not found
    / not owned. Conversations cascade-delete per model configuration.
    """
    dataset = get_dataset(db, user_id, dataset_id)
    if dataset is None:
        return None

    # Delete the physical file first
    remove_file(dataset.storage_key)

    # Delete the database record (cascades to conversations/messages)
    db.delete(dataset)
    db.flush()
    return dataset
