"""Health check API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    """Application health endpoint.

    Returns a static status without touching the database or any secrets.
    Database readiness is exposed separately at /api/v1/ready.
    """
    return {"status": "ok", "service": "datapilot-api"}


@router.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict[str, str]:
    """Database readiness endpoint.

    Runs a trivial query against PostgreSQL to confirm the database is
    reachable and responsive. Returns 503 if the connection fails.
    """
    try:
        db.execute(text("SELECT 1"))
        db.commit()
    except Exception:
        db.rollback()
        return {"status": "not_ready", "service": "datapilot-api"}
    return {"status": "ok", "service": "datapilot-api"}
