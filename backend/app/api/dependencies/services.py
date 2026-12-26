"""FastAPI dependency container managing shared, lazy-loaded RAG services."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from fastapi import Header, Request

from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.memory import apply_low_memory_env_defaults, log_memory
from app.core.security import verify_admin_api_key
from app.db.sqlite_store import SQLiteStore
from app.embeddings.service import EmbeddingService
from app.rag.generators.factory import create_llm_provider
from app.rag.pipeline import RAGPipeline
from app.retrieval.bm25_index import BM25Index
from app.retrieval.reranker import CrossEncoderReranker
from app.retrieval.service import RetrievalService
from app.vectorstore.chroma_store import ChromaVectorStore

if TYPE_CHECKING:
    from app.evaluation.evaluator import RAGEvaluator

logger = get_logger(__name__)


@dataclass
class ServiceContainer:
    settings: Settings
    store: SQLiteStore
    embedding_service: EmbeddingService
    vector_store: ChromaVectorStore
    bm25_index: BM25Index
    retrieval_service: RetrievalService
    rag_pipeline: RAGPipeline
    _evaluator: RAGEvaluator | None = field(default=None, repr=False)
    _eval_lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @property
    def evaluator(self) -> RAGEvaluator:
        """Lazily import and construct RAGEvaluator only when evaluation endpoints are invoked."""
        if self._evaluator is None:
            with self._eval_lock:
                if self._evaluator is None:
                    from app.evaluation.evaluator import RAGEvaluator

                    self._evaluator = RAGEvaluator(
                        settings=self.settings,
                        retrieval_service=self.retrieval_service,
                        rag_pipeline=self.rag_pipeline,
                        store=self.store,
                    )
        return self._evaluator


def build_service_container(settings: Settings | None = None) -> ServiceContainer:
    apply_low_memory_env_defaults()
    cfg = settings or get_settings()
    store = SQLiteStore(cfg.sqlite_path)
    embedding_service = EmbeddingService(
        model_name=cfg.embedding_model,
        batch_size=cfg.embedding_batch_size,
    )
    vector_store = ChromaVectorStore(
        persist_dir=cfg.chroma_path,
        collection_name=cfg.chroma_collection_name,
        embedding_model=cfg.embedding_model,
        chunk_strategy_version=cfg.chunk_strategy_version,
        chunk_size_tokens=cfg.chunk_size_tokens,
        chunk_overlap_tokens=cfg.chunk_overlap_tokens,
    )
    # Build BM25 lazily on first lexical/hybrid query instead of loading all chunks during boot.
    bm25_index = BM25Index()

    reranker = CrossEncoderReranker(cfg.reranker_model) if cfg.use_reranker else None
    retrieval_service = RetrievalService(
        embedding_service=embedding_service,
        vector_store=vector_store,
        bm25_index=bm25_index,
        reranker=reranker,
        default_strategy=cfg.retrieval_strategy,
        default_top_k=cfg.retrieval_top_k,
        candidate_k=cfg.retrieval_candidate_k,
        rrf_k=cfg.rrf_k,
        min_relevance_score=cfg.min_relevance_score,
        use_reranker=cfg.use_reranker,
    )

    llm_provider = None
    if cfg.is_llm_configured:
        try:
            llm_provider = create_llm_provider(cfg)
            logger.info("Initialized LLM provider: %s (%s)", cfg.llm_provider, cfg.active_llm_model)
        except Exception as exc:
            logger.warning("LLM provider initialization deferred: %s", exc)
    else:
        for warning in cfg.config_warnings():
            logger.warning(warning)

    rag_pipeline = RAGPipeline(
        settings=cfg,
        retrieval_service=retrieval_service,
        store=store,
        llm_provider=llm_provider,
    )
    log_memory("container_ready")
    return ServiceContainer(
        settings=cfg,
        store=store,
        embedding_service=embedding_service,
        vector_store=vector_store,
        bm25_index=bm25_index,
        retrieval_service=retrieval_service,
        rag_pipeline=rag_pipeline,
    )


def get_container(request: Request) -> ServiceContainer:
    return request.app.state.container


def require_admin(
    request: Request,
    x_admin_api_key: str | None = Header(default=None, alias="X-Admin-API-Key"),
) -> None:
    container = get_container(request)
    verify_admin_api_key(x_admin_api_key, container.settings.admin_api_key)
