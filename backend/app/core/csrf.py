"""CSRF protection for cookie-based authentication.

Implements a double-submit cookie pattern:
- On login, the server sets an HTTP-only auth cookie AND a non-HTTP-only CSRF cookie.
- The frontend reads the CSRF cookie and sends it back in the `X-CSRF-Token` header
  on every state-changing request (POST/PUT/DELETE).
- The server validates that the header value matches the CSRF cookie value.

This prevents cross-site request forgery because a malicious site cannot read
the CSRF cookie (it's not sent cross-site by the browser due to SameSite)
and therefore cannot forge the matching header.
"""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request, status


def generate_csrf_token() -> str:
    """Generate a cryptographically random CSRF token."""
    return secrets.token_urlsafe(32)


def set_csrf_cookie(response, token: str, secure: bool, samesite: str = "lax") -> None:
    """Set the CSRF token cookie (non-HTTP-only so the frontend can read it)."""
    response.set_cookie(
        key="csrf_token",
        value=token,
        httponly=False,
        secure=secure,
        samesite=samesite,
        path="/",
        max_age=None,  # session-length, tied to auth session
    )


def clear_csrf_cookie(response) -> None:
    """Clear the CSRF cookie on logout."""
    response.delete_cookie(key="csrf_token", path="/")


def validate_csrf(
    request: Request,
    csrf_token: Annotated[str | None, Cookie()] = None,
) -> None:
    """Validate CSRF token for state-changing requests.

    Compares the `X-CSRF-Token` header against the `csrf_token` cookie.
    Raises 403 if they don't match or the cookie is missing.
    """
    if request.method in ("GET", "HEAD", "OPTIONS", "TRACE"):
        return

    header_token = request.headers.get("X-CSRF-Token")
    if not header_token or not csrf_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token missing",
        )
    if not secrets.compare_digest(header_token, csrf_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token mismatch",
        )


def require_csrf(
    request: Request,
    csrf_token: Annotated[str | None, Cookie()] = None,
) -> None:
    """Dependency that enforces CSRF validation on state-changing routes."""
    validate_csrf(request, csrf_token)
