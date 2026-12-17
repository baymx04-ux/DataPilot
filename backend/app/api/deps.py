"""API dependencies: database session, current user, and orchestrator."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.core.config import settings
from app.core.security import verify_token
from app.database.session import SessionLocal, get_db


def get_current_user_email(
    request: Request,
) -> str:
    """Extract the current user's email from the Authorization: Bearer header.

    Raises 401 if no valid token is present.
    """
    authorization = request.headers.get("Authorization")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization[len("Bearer "):]
    email = verify_token(token)
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return email


def get_current_user(
    email: Annotated[str, Depends(get_current_user_email)],
    db=Depends(get_db),
):
    """Get the current authenticated User from the database.

    Raises 401 if the user does not exist or is inactive.
    """
    from app.database.models.user import User

    user = db.query(User).filter_by(email=email).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User inactive",
        )
    return user


def get_orchestrator():
    """Build an OrchestratorService with all required sub-services.

    Wires together: GeminiProvider → PlannerService + CodeGenerationService,
    SandboxManager, VerificationService, ResponseComposer.
    """
    from app.services.ai.code_generator import CodeGenerationService
    from app.services.ai.gemini_provider import GoogleGenaiProvider
    from app.services.ai.planner import PlannerService
    from app.services.orchestrator.response_composer import ResponseComposer
    from app.services.orchestrator.service import OrchestratorService
    from app.services.sandbox.manager import SandboxManager
    from app.services.verification.service import VerificationService

    provider = GoogleGenaiProvider()
    planner = PlannerService(provider=provider)
    code_generator = CodeGenerationService(provider=provider)
    sandbox_manager = SandboxManager()
    verification_service = VerificationService()
    response_composer = ResponseComposer()

    return OrchestratorService(
        planner=planner,
        code_generator=code_generator,
        sandbox_manager=sandbox_manager,
        verification_service=verification_service,
        response_composer=response_composer,
    )
