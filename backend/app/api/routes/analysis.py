"""Analysis routes: run status, generated code, and verification results."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.database.models.analysis_run import AnalysisRun
from app.database.models.conversation import Conversation
from app.database.models.execution_log import ExecutionLog
from app.database.models.user import User
from app.database.models.verification_result import VerificationResult

router = APIRouter(prefix="/analysis", tags=["analysis"])


def _get_analysis_run(
    db: Session,
    user_id: uuid.UUID,
    run_id: uuid.UUID,
) -> AnalysisRun | None:
    """Get an analysis run by ID, enforcing conversation ownership."""
    return (
        db.query(AnalysisRun)
        .join(Conversation, AnalysisRun.conversation_id == Conversation.id)
        .filter(
            AnalysisRun.id == run_id,
            Conversation.user_id == user_id,
        )
        .first()
    )


@router.get("/{run_id}")
def get_analysis_run(
    current_user: Annotated[User, Depends(get_current_user)],
    run_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> dict:
    """Get the status and result of an analysis run.

    Ownership is enforced via the conversation the run belongs to.
    """
    run = _get_analysis_run(db, current_user.id, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis run not found",
        )

    return {
        "run_id": str(run.id),
        "conversation_id": str(run.conversation_id),
        "status": run.status,
        "question": run.question,
        "answer": run.final_answer,
        "verification_status": run.verification_status,
        "error_code": run.error_code,
        "error_message": run.error_message,
        "attempt_count": run.attempt_count,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "completed_at": run.completed_at.isoformat()
        if run.completed_at
        else None,
        "duration_ms": run.duration_ms,
        "created_at": run.created_at.isoformat() if run.created_at else None,
    }


@router.get("/{run_id}/code")
def get_analysis_code(
    current_user: Annotated[User, Depends(get_current_user)],
    run_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> dict:
    """Get the generated Python code for an analysis run.

    Returns the code from the latest execution log entry.
    Ownership is enforced via the conversation the run belongs to.
    """
    run = _get_analysis_run(db, current_user.id, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis run not found",
        )

    # Get the latest execution log for this run
    log = (
        db.query(ExecutionLog)
        .filter(ExecutionLog.analysis_run_id == run.id)
        .order_by(ExecutionLog.attempt_number.desc())
        .first()
    )

    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No execution log found for this analysis run",
        )

    return {
        "run_id": str(run.id),
        "attempt_number": log.attempt_number,
        "generated_code": log.generated_code,
        "code_hash": log.code_hash,
        "execution_status": log.execution_status,
        "exit_code": log.exit_code,
        "duration_ms": log.duration_ms,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }


@router.get("/{run_id}/verification")
def get_analysis_verification(
    current_user: Annotated[User, Depends(get_current_user)],
    run_id: Annotated[uuid.UUID, Path(...)],
    db: Session = Depends(get_db),
) -> dict:
    """Get the verification result for an analysis run.

    Ownership is enforced via the conversation the run belongs to.
    """
    run = _get_analysis_run(db, current_user.id, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis run not found",
        )

    # Get the latest verification result for this run
    result = (
        db.query(VerificationResult)
        .filter(VerificationResult.analysis_run_id == run.id)
        .order_by(VerificationResult.created_at.desc())
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No verification result found for this analysis run",
        )

    return {
        "run_id": str(run.id),
        "metric_name": result.metric_name,
        "primary_method": result.primary_method,
        "independent_method": result.independent_method,
        "primary_value_json": result.primary_value_json,
        "independent_value_json": result.independent_value_json,
        "comparison_status": result.comparison_status,
        "tolerance_json": result.tolerance_json,
        "explanation": result.explanation,
        "created_at": result.created_at.isoformat() if result.created_at else None,
    }
