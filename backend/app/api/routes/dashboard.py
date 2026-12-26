"""User-scoped dashboard summary, saved answers, and feedback history routes."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, Field

from app.api.dependencies.services import ServiceContainer, get_container
from app.api.routes.auth import _clear_session_cookie, extract_auth_token
from app.core.auth import hash_session_token
from app.core.exceptions import AuthorizationError, ResourceNotFoundError

router = APIRouter(tags=["Dashboard"])


def get_optional_user(
    token: str | None = Depends(extract_auth_token),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any] | None:
    if not token:
        return None
    return container.store.get_user_by_session_hash(hash_session_token(token))


def get_active_or_guest_user(
    response: Response,
    token: str | None = Depends(extract_auth_token),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    """Return active user if valid; clear stale cookie and fall back to guest workspace otherwise."""
    if token:
        user = container.store.get_user_by_session_hash(hash_session_token(token))
        if user is not None:
            return user
        # Clear any stale HttpOnly cookie (e.g., after container restart) so users aren't stuck on 401.
        _clear_session_cookie(response, is_prod=(container.settings.app_env == "production"))
    return container.store.ensure_guest_user()


def require_user(
    user: dict[str, Any] | None = Depends(get_optional_user),
) -> dict[str, Any]:
    if user is None:
        raise AuthorizationError("Authentication required.", error_code="UNAUTHENTICATED")
    return user


class SaveAnswerRequest(BaseModel):
    message_id: str = Field(..., min_length=1, max_length=100)
    conversation_id: str = Field(..., min_length=1, max_length=100)
    question: str = Field(..., min_length=1, max_length=2000)
    answer: str = Field(..., min_length=1, max_length=16000)
    citations: list[dict[str, Any]] = Field(default_factory=list)


@router.get("/dashboard/summary")
def get_dashboard_summary(
    user: dict[str, Any] = Depends(get_active_or_guest_user),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    activity = container.store.get_user_activity_summary(user["user_id"])
    recent_convs = container.store.list_conversations(limit=5, user_id=user["user_id"])

    # Real system notifications only (never fabricated alerts)
    notifications: list[dict[str, str]] = []
    if not container.settings.is_llm_configured:
        env_var = (
            "GEMINI_API_KEY"
            if container.settings.llm_provider == "gemini"
            else "OPENAI_API_KEY"
        )
        notifications.append(
            {
                "id": "llm-key",
                "title": "LLM API key required for live chat",
                "detail": f"Configure {env_var} in backend/.env to generate AI answers.",
                "severity": "warning",
            }
        )
    qual_path = container.settings.processed_path / "data_quality_report.json"
    if qual_path.exists():
        qual = json.loads(qual_path.read_text(encoding="utf-8"))
        anom_count = len(qual.get("anomalies", []))
        if anom_count > 0:
            notifications.append(
                {
                    "id": "source-audit",
                    "title": f"{anom_count} source policy anomalies flagged",
                    "detail": "Malformed figures and cross-ref conflicts are retained and flagged in Knowledge Base.",
                    "severity": "info",
                }
            )

    return {
        "user": user,
        "activity": activity,
        "recent_conversations": recent_convs,
        "notifications": notifications,
    }


@router.get("/saved-answers")
def list_saved_answers(
    user: dict[str, Any] = Depends(get_active_or_guest_user),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    return container.store.list_saved_answers(user["user_id"])


@router.post("/saved-answers", status_code=status.HTTP_201_CREATED)
def create_saved_answer(
    payload: SaveAnswerRequest,
    user: dict[str, Any] = Depends(get_active_or_guest_user),
    container: ServiceContainer = Depends(get_container),
) -> dict[str, Any]:
    return container.store.save_answer(
        user_id=user["user_id"],
        message_id=payload.message_id,
        conversation_id=payload.conversation_id,
        question=payload.question,
        answer=payload.answer,
        citations=payload.citations,
    )


@router.delete("/saved-answers/{saved_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_answer(
    saved_id: str,
    user: dict[str, Any] = Depends(get_active_or_guest_user),
    container: ServiceContainer = Depends(get_container),
) -> Response:
    deleted = container.store.delete_saved_answer(saved_id=saved_id, user_id=user["user_id"])
    if not deleted:
        raise ResourceNotFoundError("Saved answer not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/feedback")
def list_my_feedback(
    user: dict[str, Any] = Depends(get_active_or_guest_user),
    container: ServiceContainer = Depends(get_container),
) -> list[dict[str, Any]]:
    return container.store.list_feedback(user["user_id"])
