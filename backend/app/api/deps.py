"""API dependencies: database session and current user."""

from __future__ import annotations

from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status

from app.core.security import verify_token
from app.database.session import SessionLocal, get_db


def get_current_user_email(
    access_token: Annotated[str | None, Cookie()] = None,
) -> str:
    """Extract the current user's email from the HTTP-only cookie.

    Raises 401 if no valid token is present.
    """
    if access_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    email = verify_token(access_token)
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
