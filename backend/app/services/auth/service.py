"""Authentication service: user registration and login."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.database.models.user import User


def register_user(db: Session, email: str, password: str) -> User:
    """Register a new user with a hashed password.

    Raises ValueError if the email is already taken.
    """
    existing = db.query(User).filter_by(email=email).first()
    if existing is not None:
        raise ValueError("Email already registered")

    user = User(
        id=uuid4(),
        email=email.lower().strip(),
        password_hash=get_password_hash(password),
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    """Authenticate a user by email and password.

    Returns the User if credentials are valid, None otherwise.
    """
    user = db.query(User).filter_by(email=email.lower().strip()).first()
    if user is None:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user
