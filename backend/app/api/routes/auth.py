"""Authentication routes: register, login, logout, me."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.config import settings
from app.core.csrf import clear_csrf_cookie, generate_csrf_token, require_csrf, set_csrf_cookie
from app.core.rate_limit import auth_rate_limiter
from app.core.security import create_access_token
from app.database.models.user import User
from app.schemas.auth import TokenResponse, UserCreate, UserLogin, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookie(response: Response, token: str) -> None:
    """Set an HTTP-only, SameSite cookie with the access token and a CSRF cookie."""
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=settings.APP_ENV == "production",
        samesite="lax" if settings.APP_ENV != "production" else "none",
        path="/",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    csrf_token = generate_csrf_token()
    set_csrf_cookie(
        response,
        csrf_token,
        secure=settings.APP_ENV == "production",
        samesite="none" if settings.APP_ENV == "production" else "lax",
    )


def _clear_auth_cookie(response: Response) -> None:
    """Clear the auth cookie and CSRF cookie."""
    response.delete_cookie(key="access_token", path="/")
    clear_csrf_cookie(response)


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(
    request: Request,
    response: Response,
    user_in: UserCreate,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a new user and return an access token.

    Rate limited to 5 requests per minute per client host.
    """
    client_host = request.client.host if request.client else "unknown"
    if not auth_rate_limiter.is_allowed(client_host):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many registration attempts. Try again later.",
        )

    from app.services.auth.service import register_user

    try:
        user = register_user(db, user_in.email, user_in.password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )
    db.commit()

    token = create_access_token(subject=user.email)
    _set_auth_cookie(response, token)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    response: Response,
    user_in: UserLogin,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate a user and return an access token.

    Rate limited to 5 requests per minute per client host.
    Returns a generic error to avoid user enumeration.
    """
    client_host = request.client.host if request.client else "unknown"
    if not auth_rate_limiter.is_allowed(client_host):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Try again later.",
        )

    from app.services.auth.service import authenticate_user

    user = authenticate_user(db, user_in.email, user_in.password)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(subject=user.email)
    _set_auth_cookie(response, token)
    return TokenResponse(access_token=token)


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    csrf_valid: Annotated[None, Depends(require_csrf)] = None,
) -> None:
    """Clear the auth cookie to end the session."""
    _clear_auth_cookie(response)


@router.get("/me", response_model=UserRead)
def get_me(current_user: User = Depends(get_current_user)) -> UserRead:
    """Return the currently authenticated user's profile."""
    return UserRead(
        id=str(current_user.id),
        email=current_user.email,
        is_active=current_user.is_active,
    )
