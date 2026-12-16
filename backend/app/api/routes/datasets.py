"""Dataset routes: upload, list, detail, preview, profile, delete."""

import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Path, Query, Request, status
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import settings
from app.core.csrf import require_csrf
from app.services.cache.service import CacheService
from app.database.models.dataset import Dataset
from app.database.models.user import User
from app.schemas.datasets import (
    DatasetDetail,
    DatasetListItem,
    DatasetListResponse,
    DatasetPreviewResponse,
    DatasetProfileResponse,
    DatasetUploadResponse,
)

logger = logging.getLogger(__name__)
from app.services.datasets import service

router = APIRouter(prefix="/datasets", tags=["datasets"])

# Media types browsers and clients use for CSV uploads. Content-Type is only
# an initial sanity check; the file extension, encoding and CSV structure are
# validated by the dataset service.
ALLOWED_CSV_MEDIA_TYPES = frozenset(
    {
        "text/csv",
        "application/csv",
        "text/plain",
        "application/vnd.ms-excel",
        "application/octet-stream",
    }
)


def _normalize_csv_media_type(content_type: str | None) -> str | None:
    """Validate and normalize a CSV upload Content-Type header.

    Returns the normalized media type (parameters stripped) or ``None`` when
    no Content-Type was provided. Raises UploadError for unsupported types.
    """
    if content_type is None:
        return None
    media_type = content_type.split(";", 1)[0].strip().lower()
    if not media_type:
        return None
    if media_type not in ALLOWED_CSV_MEDIA_TYPES:
        raise service.UploadError(
            "Invalid file type. Only CSV files are accepted."
        )
    return media_type


def _dataset_list_item(dataset: Dataset) -> DatasetListItem:
    return DatasetListItem(
        id=str(dataset.id),
        name=dataset.name,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        status=dataset.status,
        created_at=dataset.created_at.isoformat()
        if dataset.created_at
        else "",
    )


def _dataset_detail(dataset: Dataset) -> DatasetDetail:
    return DatasetDetail(
        id=str(dataset.id),
        name=dataset.name,
        storage_key=dataset.storage_key,
        original_filename=dataset.original_filename,
        content_type=dataset.content_type,
        file_size_bytes=dataset.file_size_bytes,
        sha256=dataset.sha256,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        schema_json=dataset.schema_json,
        profile_json=dataset.profile_json,
        status=dataset.status,
        created_at=dataset.created_at.isoformat()
        if dataset.created_at
        else "",
    )


@router.post("", response_model=DatasetUploadResponse, status_code=201)
def upload_dataset(
    current_user: Annotated[User, Depends(get_current_user)],
    file: Annotated[UploadFile, File(...)] = ...,
    db: Session = Depends(get_db),
    csrf_valid: Annotated[None, Depends(require_csrf)] = None,
) -> DatasetUploadResponse:
    """Upload and validate a CSV file.

    Validates extension, encoding, size, headers, row/column limits,
    and malformed rows. Stores the file privately under a generated UUID
    key and persists metadata to PostgreSQL.
    """
    # Validate and normalize Content-Type header when provided
    try:
        content_type = _normalize_csv_media_type(file.content_type)
    except service.UploadError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )

    # Bound the upload read to one byte over the configured limit so a
    # malicious client cannot force unbounded memory usage.
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    contents = file.file.read(max_bytes + 1)
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "File exceeds maximum size of "
                f"{settings.MAX_UPLOAD_SIZE_MB} MB"
            ),
        )

    try:
        dataset = service.process_upload(
            db,
            current_user.id,
            filename=file.filename,
            contents=contents,
            content_type=content_type,
        )
        db.commit()
    except service.UploadError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:  # pragma: no cover - defensive
        # If persistence/commit failed, avoid leaving an orphaned file behind.
        db.rollback()
        try:
            if "dataset" in locals():
                service.remove_file(dataset.storage_key)
        except Exception:
            logger.warning("Failed to clean up orphaned upload file")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process upload",
        ) from exc

    return DatasetUploadResponse(
        id=str(dataset.id),
        name=dataset.name,
        storage_key=dataset.storage_key,
        original_filename=dataset.original_filename,
        content_type=dataset.content_type,
        file_size_bytes=dataset.file_size_bytes,
        sha256=dataset.sha256,
        row_count=dataset.row_count,
        column_count=dataset.column_count,
        status=dataset.status,
        created_at=dataset.created_at.isoformat() if dataset.created_at else "",
    )


@router.get("", response_model=DatasetListResponse)
def list_datasets(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1, description="Page number")] = 1,
    page_size: Annotated[
        int, Query(ge=1, le=100, description="Items per page")
    ] = 20,
) -> DatasetListResponse:
    """List the authenticated user's datasets with pagination."""
    items, total = service.list_datasets(
        db, current_user.id, page=page, page_size=page_size
    )
    return DatasetListResponse(
        items=[_dataset_list_item(d) for d in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{dataset_id}", response_model=DatasetDetail)
def get_dataset(
    current_user: Annotated[User, Depends(get_current_user)],
    dataset_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> DatasetDetail:
    """Get a dataset's metadata by ID. Ownership is enforced."""
    dataset = service.get_dataset(db, current_user.id, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found",
        )
    if service.profile_needs_refresh(dataset):
        service.ensure_dataset_profile(db, dataset)
        db.commit()
    return _dataset_detail(dataset)


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
)
def preview_dataset(
    current_user: Annotated[User, Depends(get_current_user)],
    dataset_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1, description="Preview page")] = 1,
    page_size: Annotated[
        int, Query(ge=1, le=100, description="Rows per preview page")
    ] = 50,
) -> DatasetPreviewResponse:
    """Return a bounded preview of the dataset's CSV contents.

    Ownership is enforced. Only a bounded window of rows is returned.
    """
    dataset = service.get_dataset(db, current_user.id, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found",
        )

    try:
        headers, rows, total_rows = service.read_preview(
            dataset.storage_key, page=page, page_size=page_size
        )
    except service.PreviewError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        )

    return DatasetPreviewResponse(
        columns=headers,
        rows=rows,
        total_rows=total_rows,
        page=page,
        page_size=page_size,
    )


@router.get("/{dataset_id}/profile", response_model=DatasetProfileResponse)
def get_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    dataset_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> DatasetProfileResponse:
    """Return the stored schema and profile for a dataset."""
    dataset = service.get_dataset(db, current_user.id, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found",
        )
    if service.profile_needs_refresh(dataset):
        service.ensure_dataset_profile(db, dataset)
        db.commit()
    return DatasetProfileResponse(
        schema=dataset.schema_json,
        profile=dataset.profile_json,
    )


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    current_user: Annotated[User, Depends(get_current_user)],
    dataset_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
    csrf_valid: Annotated[None, Depends(require_csrf)] = None,
) -> None:
    """Delete a dataset's physical file and database record.

    Ownership is enforced. Conversations referencing the dataset are
    cascade-deleted per model configuration.
    """
    deleted = service.delete_dataset(db, current_user.id, dataset_id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found",
        )
    storage_key = deleted.storage_key
    db.commit()

    # Only remove the physical file after the database delete commits so a
    # failed commit cannot lose the file.
    service.remove_file(storage_key)

    # Invalidate cached analysis results for this dataset so stale results
    # are not served after deletion.
    try:
        cache_service = CacheService(db=db)
        cache_service.invalidate_for_dataset(
            user_id=str(current_user.id),
            dataset_id=str(dataset_id),
        )
    except Exception:
        # Cache invalidation must not fail the deletion
        logger.warning("Cache invalidation failed for dataset %s", dataset_id)
