"""Security utilities: password hashing and JWT token handling."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.core.config import settings

# Password hashing context using bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token.

    The subject is the user's email (unique identifier).
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    expire = datetime.now(timezone.utc) + expires_delta
    to_encode = {"sub": subject, "exp": expire}
    return jwt.encode(
        to_encode, settings.APP_SECRET_KEY, algorithm="HS256"
    )


def verify_token(token: str) -> str | None:
    """Verify a JWT token and return the subject (email) if valid.

    Returns None if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(
            token, settings.APP_SECRET_KEY, algorithms=["HS256"]
        )
        email: str | None = payload.get("sub")
        return email
    except jwt.PyJWTError:
        return None
