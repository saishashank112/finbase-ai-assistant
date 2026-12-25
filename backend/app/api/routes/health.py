"""Health & runtime readiness endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies.services import ServiceContainer, get_container
from app.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check(container: ServiceContainer = Depends(get_container)) -> HealthResponse:
    cfg = container.settings
    indexed = container.vector_store.count()
    return HealthResponse(
        status="ok",
        app_name=cfg.app_name,
        version=cfg.app_version,
        environment=cfg.app_env,
        llm_provider=cfg.llm_provider,
        llm_model=cfg.active_llm_model,
        llm_configured=cfg.is_llm_configured,
        embedding_model=cfg.embedding_model,
        retrieval_strategy=cfg.retrieval_strategy,
        use_reranker=cfg.use_reranker,
        vector_store_ready=indexed > 0,
        indexed_chunks=indexed,
        warnings=cfg.config_warnings(),
    )
