"""Chat, SSE streaming, conversation history, and feedback endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import StreamingResponse

from app.api.dependencies.services import ServiceContainer, get_container
from app.api.routes.dashboard import get_optional_user
from app.core.exceptions import AuthorizationError, ResourceNotFoundError
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationDetail,
    ConversationSummary,
)
from app.schemas.feedback import FeedbackRequest, FeedbackResponse

router = APIRouter(tags=["Chat & Conversations"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    user: dict | None = Depends(get_optional_user),
    container: ServiceContainer = Depends(get_container),
) -> ChatResponse:
    try:
        result = container.rag_pipeline.answer(
            query=payload.query,
            conversation_id=payload.conversation_id,
            category_filter=payload.category_filter,
            retrieval_strategy=payload.retrieval_strategy,
            persist=True,
            user_id=user["user_id"] if user else None,
        )
    except PermissionError as exc:
        raise AuthorizationError(str(exc), status_code=403) from exc
    return ChatResponse(**result)


@router.post("/chat/stream")
def chat_stream(
    payload: ChatRequest,
    request: Request,
    user: dict | None = Depends(get_optional_user),
    container: ServiceContainer = Depends(get_container),
) -> StreamingResponse:
    _ = request
    generator = container.rag_pipeline.stream_events(
        query=payload.query,
        conversation_id=payload.conversation_id,
        category_filter=payload.category_filter,
        retrieval_strategy=payload.retrieval_strategy,
        user_id=user["user_id"] if user else None,
    )
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/conversations", response_model=list[ConversationSummary])
def list_conversations(
    limit: int = 50,
    user: dict | None = Depends(get_optional_user),
    container: ServiceContainer = Depends(get_container),
) -> list[ConversationSummary]:
    rows = container.store.list_conversations(
        limit=max(1, min(limit, 200)),
        user_id=user["user_id"] if user else None,
    )
    return [ConversationSummary(**row) for row in rows]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: str,
    user: dict | None = Depends(get_optional_user),
    container: ServiceContainer = Depends(get_container),
) -> ConversationDetail:
    detail = container.store.get_conversation(
        conversation_id, user_id=user["user_id"] if user else None
    )
    if detail is None:
        raise ResourceNotFoundError(f"Conversation '{conversation_id}' not found.")
    return ConversationDetail(**detail)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    user: dict | None = Depends(get_optional_user),
    container: ServiceContainer = Depends(get_container),
) -> Response:
    deleted = container.store.delete_conversation(
        conversation_id, user_id=user["user_id"] if user else None
    )
    if not deleted:
        raise ResourceNotFoundError(f"Conversation '{conversation_id}' not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackRequest,
    container: ServiceContainer = Depends(get_container),
) -> FeedbackResponse:
    try:
        saved = container.store.save_feedback(
            message_id=payload.message_id,
            conversation_id=payload.conversation_id,
            rating=payload.rating,
            comment=payload.comment,
        )
    except KeyError as exc:
        raise ResourceNotFoundError(str(exc)) from exc
    return FeedbackResponse(**saved)
