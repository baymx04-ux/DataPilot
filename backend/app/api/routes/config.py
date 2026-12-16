"""Public-safe runtime configuration endpoint for the authenticated UI."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import get_current_user
from app.core.config import settings
from app.database.models.user import User

router = APIRouter(tags=["config"])


class PublicConfig(BaseModel):
    app_name: str
    ai_model: str
    max_upload_size_mb: int
    max_csv_rows: int
    max_csv_columns: int
    gemini_timeout_seconds: int
    sandbox_timeout_seconds: int
    max_agent_attempts: int
    max_concurrent_sandbox_jobs: int


@router.get("/config", response_model=PublicConfig)
def get_public_config(
    current_user: Annotated[User, Depends(get_current_user)],
) -> PublicConfig:
    """Return non-secret runtime settings for the authenticated UI.

    Never includes API keys, database URLs, secret keys, or sandbox image
    internals.
    """
    return PublicConfig(
        app_name=settings.APP_NAME,
        ai_model=settings.GEMINI_MODEL or "not configured",
        max_upload_size_mb=settings.MAX_UPLOAD_SIZE_MB,
        max_csv_rows=settings.MAX_CSV_ROWS,
        max_csv_columns=settings.MAX_CSV_COLUMNS,
        gemini_timeout_seconds=settings.GEMINI_TIMEOUT_SECONDS,
        sandbox_timeout_seconds=settings.SANDBOX_TIMEOUT_SECONDS,
        max_agent_attempts=settings.MAX_AGENT_ATTEMPTS,
        max_concurrent_sandbox_jobs=settings.MAX_CONCURRENT_SANDBOX_JOBS,
    )
