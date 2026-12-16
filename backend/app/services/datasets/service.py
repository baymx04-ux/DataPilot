"""CSV upload validation and dataset storage service."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, BinaryIO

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


def _infer_column_type(values: list[str]) -> str:
    """Infer a concise column type from non-empty string cell values."""
    non_empty = [v.strip() for v in values if v is not None and v.strip() != ""]
    if not non_empty:
        return "text"

    sample = non_empty[:500]
    if all(v.lower() in ("true", "false") for v in sample):
        return "boolean"

    int_ok = True
    float_ok = True
    for v in sample:
        try:
            int(v)
        except ValueError:
            int_ok = False
        try:
            float(v)
        except ValueError:
            float_ok = False
            break
    if int_ok:
        return "integer"
    if float_ok:
        return "number"
    return "text"


def _parse_float(value: str) -> float | None:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if parsed != parsed or parsed in (float("inf"), float("-inf")):
        return None
    return parsed


def _count_duplicate_rows(data_rows: list[list[str]]) -> int:
    """Count rows that duplicate an earlier row (exact cell match)."""
    seen: set[tuple[str, ...]] = set()
    duplicates = 0
    for row in data_rows:
        key = tuple(
            cell.strip() if isinstance(cell, str) else str(cell) for cell in row
        )
        if key in seen:
            duplicates += 1
        else:
            seen.add(key)
    return duplicates


def compute_schema_and_profile(
    headers: list[str],
    data_rows: list[list[str]],
    *,
    max_samples: int = 5,
    max_sample_chars: int = 100,
    max_top_values: int = 5,
) -> tuple[dict[str, str], dict[str, Any]]:
    """Build column type schema and an enriched dataset/column profile.

    The profile contains dataset-level counts plus per-column inferred type,
    missing/unique statistics, bounded samples and lightweight numeric or
    categorical summaries.
    """
    schema: dict[str, str] = {}
    columns: dict[str, dict[str, Any]] = {}
    row_count = len(data_rows)

    for col_idx, header in enumerate(headers):
        raw_values = [
            row[col_idx] if col_idx < len(row) else ""
            for row in data_rows
        ]
        normalized = [
            value.strip() if isinstance(value, str) else ("" if value is None else str(value).strip())
            for value in raw_values
        ]
        missing_count = sum(1 for value in normalized if value == "")
        inferred_type = _infer_column_type(raw_values)
        schema[header] = inferred_type

        non_empty = [value for value in normalized if value != ""]
        unique_count = len(set(non_empty))
        samples: list[str] = []
        for value in dict.fromkeys(non_empty):
            samples.append(value[:max_sample_chars])
            if len(samples) >= max_samples:
                break

        missing_percentage = (
            round((missing_count / row_count) * 100, 2) if row_count else 0.0
        )
        stats: dict[str, Any] = {
            "inferred_type": inferred_type,
            "missing_count": missing_count,
            "missing_percentage": missing_percentage,
            "unique_count": unique_count,
            "samples": samples,
            "numeric_summary": None,
            "categorical_summary": None,
        }

        if inferred_type in ("integer", "number") and non_empty:
            numeric_values = [
                parsed
                for value in non_empty
                if (parsed := _parse_float(value)) is not None
            ]
            if numeric_values:
                sorted_values = sorted(numeric_values)
                mid = len(sorted_values) // 2
                median = (
                    sorted_values[mid]
                    if len(sorted_values) % 2 == 1
                    else (sorted_values[mid - 1] + sorted_values[mid]) / 2
                )
                stats["numeric_summary"] = {
                    "min": min(numeric_values),
                    "max": max(numeric_values),
                    "mean": round(sum(numeric_values) / len(numeric_values), 6),
                    "median": median,
                }
        elif non_empty:
            counts = Counter(non_empty)
            stats["categorical_summary"] = {
                "top_values": [
                    {"value": value[:max_sample_chars], "count": count}
                    for value, count in counts.most_common(max_top_values)
                ]
            }

        columns[header] = stats

    profile: dict[str, Any] = {
        "row_count": row_count,
        "column_count": len(headers),
        "duplicate_row_count": _count_duplicate_rows(data_rows),
        "columns": columns,
    }
    return schema, profile


def extract_sample_values(profile_value: Any) -> dict[str, list[str]]:
    """Extract bounded sample values from enriched or legacy profile data.

    Supports:
    * Enriched profiles: ``{"columns": {col: {"samples": [...]}}}``
    * Legacy profiles: ``{col: ["sample", ...]}``
    * Legacy object profiles: ``{col: {"samples": [...]}}``
    """
    profile = parse_json_field(profile_value)
    samples: dict[str, list[str]] = {}

    columns = profile.get("columns")
    if isinstance(columns, dict):
        for column, stats in columns.items():
            if isinstance(stats, dict):
                raw = stats.get("samples")
                if isinstance(raw, list):
                    samples[str(column)] = [str(value) for value in raw]
            elif isinstance(stats, list):
                samples[str(column)] = [str(value) for value in stats]
        return samples

    for column, value in profile.items():
        if isinstance(value, list):
            samples[str(column)] = [str(item) for item in value]
        elif isinstance(value, dict):
            raw = value.get("samples")
            if isinstance(raw, list):
                samples[str(column)] = [str(item) for item in raw]
    return samples


def parse_json_field(value: Any) -> dict[str, Any]:
    """Parse a Text/dict JSON column into a dictionary safely."""
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return {}
    return {}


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
    schema_json: dict[str, Any] | None = None,
    profile_json: dict[str, Any] | None = None,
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
        schema_json=json.dumps(schema_json) if schema_json is not None else None,
        profile_json=json.dumps(profile_json) if profile_json is not None else None,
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
    """Full upload pipeline: validate, hash, store, profile, persist.

    Returns the created Dataset record.
    """
    # 1. Extension check (initial, not sole)
    validate_csv_extension(filename)

    # 2. Decode and enforce size
    text = read_and_decode_contents(contents)

    # 3. Parse and validate CSV structure
    headers, data_rows = parse_csv(text)

    # 4. Infer column schema and bounded sample values
    schema_json, profile_json = compute_schema_and_profile(headers, data_rows)

    # 5. Compute content hash
    sha256 = compute_sha256(contents)

    # 6. Generate server-controlled storage key (never original filename)
    storage_key = f"{uuid.uuid4()}.csv"

    # 7. Store file privately
    store_file(contents, storage_key)

    # 8. Persist metadata; if persistence fails, do not leave an orphan file.
    try:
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
            schema_json=schema_json,
            profile_json=profile_json,
        )
    except Exception:
        remove_file(storage_key)
        raise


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
    start = (page - 1) * page_size
    end = start + page_size

    try:
        with target.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            try:
                headers = next(reader)
            except StopIteration:
                return [], [], 0
            for row in reader:
                row_index = total_rows
                total_rows += 1
                if start <= row_index < end:
                    preview_rows.append(row)
    except (csv.Error, UnicodeDecodeError, OSError) as exc:
        raise PreviewError(f"Unable to read dataset file: {exc}")

    return headers, preview_rows, total_rows


def update_profile(
    db: Session,
    dataset: Dataset,
    schema: dict | None,
    profile: dict | None,
) -> Dataset:
    """Store schema and profile JSON on a dataset record."""
    dataset.schema_json = json.dumps(schema) if isinstance(schema, dict) else schema
    dataset.profile_json = json.dumps(profile) if isinstance(profile, dict) else profile
    db.flush()
    return dataset


def profile_needs_refresh(dataset: Dataset) -> bool:
    """Return True when a dataset has no current enriched schema/profile."""
    schema = parse_json_field(dataset.schema_json)
    profile = parse_json_field(dataset.profile_json)
    if not schema or not profile:
        return True

    columns = profile.get("columns")
    if not isinstance(columns, dict):
        return True
    for key in ("row_count", "column_count", "duplicate_row_count"):
        if not isinstance(profile.get(key), int):
            return True

    for header in schema:
        stats = columns.get(header)
        if not isinstance(stats, dict):
            return True
        if not isinstance(stats.get("inferred_type"), str):
            return True
        if not isinstance(stats.get("missing_count"), int):
            return True
        if not isinstance(stats.get("unique_count"), int):
            return True
        if not isinstance(stats.get("samples"), list):
            return True
    return False


def ensure_dataset_profile(
    db: Session,
    dataset: Dataset,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return parsed schema/profile, recomputing legacy data when needed."""
    schema = parse_json_field(dataset.schema_json)
    profile = parse_json_field(dataset.profile_json)
    if schema and not profile_needs_refresh(dataset):
        return schema, profile

    try:
        target = resolve_storage_path(dataset.storage_key)
        if not target.exists():
            return schema, profile
        with target.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.reader(fh)
            try:
                headers = next(reader)
            except StopIteration:
                return schema, profile
            data_rows = list(reader)
    except (UploadError, csv.Error, OSError, UnicodeDecodeError):
        return schema, profile

    schema, profile = compute_schema_and_profile(headers, data_rows)
    update_profile(db, dataset, schema, profile)
    return schema, profile


def delete_dataset(
    db: Session,
    user_id: uuid.UUID,
    dataset_id: uuid.UUID,
) -> Dataset | None:
    """Delete a dataset's database record.

    Enforces ownership. Returns the deleted dataset or None if not found
    / not owned. The physical file is removed by the caller after the
    database commit succeeds so a failed commit cannot lose the file.
    Conversations cascade-delete per model configuration.
    """
    dataset = get_dataset(db, user_id, dataset_id)
    if dataset is None:
        return None

    db.delete(dataset)
    db.flush()
    return dataset
