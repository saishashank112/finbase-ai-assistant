"""Authentication endpoints: signup, signin, session lookup, signout, forgot-password."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Cookie, Depends, Header, Response, status

from app.api.dependencies.services import ServiceContainer, get_container
from app.core.auth import (
    generate_session_token,
    hash_password,
    hash_session_token,
    verify_password,
)
from app.core.exceptions import AuthorizationError, FinBaseError, InputValidationError
from app.schemas.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    SigninRequest,
    SignupRequest,
    UserProfile,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

SESSION_COOKIE_NAME = "finbase_session"


def extract_auth_token(
    authorization: str | None = Header(default=None),
    cookie_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> str | None:
    """Extract session token prioritizing Authorization Bearer over optional HttpOnly cookie."""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        if token:
            return token
    return cookie_token or None


def _cookie_params(is_prod: bool) -> dict[str, object]:
    """Cross-site HTTPS uses SameSite=None; Secure; local HTTP uses SameSite=Lax."""
    return {
        "httponly": True,
        "samesite": "none" if is_prod else "lax",
        "secure": is_prod,
        "path": "/",
    }


def _set_session_cookie(response: Response, token: str, *, remember_me: bool, is_prod: bool) -> None:
    max_age = (30 if remember_me else 7) * 24 * 60 * 60
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=max_age,
        **_cookie_params(is_prod),
    )


def _clear_session_cookie(response: Response, *, is_prod: bool) -> None:
    response.delete_cookie(key=SESSION_COOKIE_NAME, **_cookie_params(is_prod))


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(
    payload: SignupRequest,
    response: Response,
    container: ServiceContainer = Depends(get_container),
) -> AuthResponse:
    if payload.password != payload.confirm_password:
        raise InputValidationError("Passwords do not match.")

    existing = container.store.get_user_by_email(payload.email)
    if existing is not None:
        raise FinBaseError(
            "An account with this email address already exists. Please sign in instead.",
            error_code="EMAIL_ALREADY_EXISTS",
            status_code=status.HTTP_409_CONFLICT,
        )

    password_hash = hash_password(payload.password)
    try:
        user = container.store.create_user(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=password_hash,
        )
    except sqlite3.IntegrityError as exc:
        raise FinBaseError(
            "An account with this email address already exists.",
            error_code="EMAIL_ALREADY_EXISTS",
            status_code=status.HTTP_409_CONFLICT,
        ) from exc

    raw_token, token_hash, expires_at = generate_session_token(remember_me=False)
    container.store.create_session(
        token_hash=token_hash,
        user_id=user["user_id"],
        expires_at=expires_at,
    )
    _set_session_cookie(
        response,
        raw_token,
        remember_me=False,
        is_prod=(container.settings.app_env == "production"),
    )
    return AuthResponse(user=UserProfile(**user), access_token=raw_token, expires_at=expires_at)


@router.post("/signin", response_model=AuthResponse)
def signin(
    payload: SigninRequest,
    response: Response,
    container: ServiceContainer = Depends(get_container),
) -> AuthResponse:
    record = container.store.get_user_by_email(payload.email)
    if record is None or not verify_password(payload.password, record["password_hash"]):
        raise AuthorizationError(
            "Invalid email address or password. Please check your credentials and try again.",
            error_code="INVALID_CREDENTIALS",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    raw_token, token_hash, expires_at = generate_session_token(remember_me=payload.remember_me)
    container.store.create_session(
        token_hash=token_hash,
        user_id=record["user_id"],
        expires_at=expires_at,
    )
    _set_session_cookie(
        response,
        raw_token,
        remember_me=payload.remember_me,
        is_prod=(container.settings.app_env == "production"),
    )
    user = {
        "user_id": record["user_id"],
        "full_name": record["full_name"],
        "email": record["email"],
        "created_at": record["created_at"],
    }
    return AuthResponse(user=UserProfile(**user), access_token=raw_token, expires_at=expires_at)


@router.get("/me", response_model=UserProfile)
def get_me(
    token: str | None = Depends(extract_auth_token),
    container: ServiceContainer = Depends(get_container),
) -> UserProfile:
    if not token:
        raise AuthorizationError("Authentication required.", error_code="UNAUTHENTICATED")
    user = container.store.get_user_by_session_hash(hash_session_token(token))
    if user is None:
        raise AuthorizationError("Session expired or invalid.", error_code="INVALID_SESSION")
    return UserProfile(**user)


@router.post("/signout", status_code=status.HTTP_204_NO_CONTENT)
def signout(
    response: Response,
    token: str | None = Depends(extract_auth_token),
    container: ServiceContainer = Depends(get_container),
) -> Response:
    if token:
        container.store.delete_session(hash_session_token(token))
    _clear_session_cookie(response, is_prod=(container.settings.app_env == "production"))
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/forgot-password")
def forgot_password(_payload: ForgotPasswordRequest):
    raise FinBaseError(
        "Password reset emails are not configured in this environment yet. "
        "Please contact FinBase Support for account recovery assistance.",
        error_code="NOT_CONFIGURED",
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
    )
