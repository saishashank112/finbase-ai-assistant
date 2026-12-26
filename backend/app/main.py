"""FastAPI application entrypoint with security middleware, CORS, and lifespan hooks."""

from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.dependencies.services import build_service_container
from app.api.routes import auth, chat, dashboard, evaluation, health, knowledge_base
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.memory import apply_low_memory_env_defaults, get_memory_snapshot_mb, log_memory

logger = get_logger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    apply_low_memory_env_defaults()
    cfg = settings or get_settings()
    configure_logging(cfg.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        log_memory("lifespan_start")
        container = build_service_container(cfg)
        app.state.container = container

        if cfg.auto_ingest_if_empty and container.vector_store.count() == 0:
            logger.info(
                "AUTO_INGEST_IF_EMPTY enabled and vector store is empty; running lazy ingestion..."
            )
            try:
                from app.ingestion.pipeline import run_full_ingestion

                run_full_ingestion(
                    cfg,
                    embedding_service=container.embedding_service,
                    vector_store=container.vector_store,
                )
                container.retrieval_service.refresh_bm25()
            except Exception as exc:
                logger.warning("Startup auto-ingestion failed: %s", exc)

        snap = log_memory("api_ready")
        logger.info(
            "FinBase API started (env=%s, chunks=%d, llm=%s:%s, configured=%s, rss=%.1fMB)",
            cfg.app_env,
            container.vector_store.count(),
            cfg.llm_provider,
            cfg.active_llm_model,
            cfg.is_llm_configured,
            snap["rss_mb"],
        )
        yield

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        description=(
            "Retrieval-Augmented Generation (RAG) API for FinBase FinTech Customer Support, "
            "grounded strictly in the six supplied FinBase knowledge-base PDFs."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # Rate limiter
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=[f"{cfg.rate_limit_per_minute}/minute"],
    )
    app.state.limiter = limiter

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(_request: Request, _exc: RateLimitExceeded) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": {
                    "code": "RATE_LIMITED",
                    "message": "Too many requests. Please wait a moment and try again.",
                }
            },
        )

    # Request body size guard, security headers & safe RSS/latency logging (no query strings/PII)
    @app.middleware("http")
    async def security_and_perf_middleware(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit():
            if int(content_length) > cfg.max_request_body_bytes:
                return JSONResponse(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    content={
                        "error": {
                            "code": "PAYLOAD_TOO_LARGE",
                            "message": f"Request body exceeds {cfg.max_request_body_bytes} bytes.",
                        }
                    },
                )
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000.0
        path = request.url.path
        if path.startswith("/api/v1/chat") or path.startswith("/api/v1/admin") or path.startswith("/api/v1/evaluation/run"):
            snap = get_memory_snapshot_mb()
            logger.info(
                "REQ %s %s -> %d (%.1fms, rss=%.1fMB, peak=%.1fMB)",
                request.method,
                path,
                response.status_code,
                duration_ms,
                snap["rss_mb"],
                snap["peak_mb"],
            )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Admin-API-Key", "Authorization"],
    )

    register_exception_handlers(app)

    prefix = "/api/v1"
    app.include_router(auth.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)
    app.include_router(health.router, prefix=prefix)
    app.include_router(knowledge_base.router, prefix=prefix)
    app.include_router(chat.router, prefix=prefix)
    app.include_router(evaluation.router, prefix=prefix)

    @app.get("/", tags=["Root"])
    def root():
        return {
            "service": cfg.app_name,
            "version": cfg.app_version,
            "docs": "/docs",
            "health": f"{prefix}/health",
        }

    return app


app = create_app()
