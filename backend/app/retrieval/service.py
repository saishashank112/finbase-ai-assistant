"""Dedicated retrieval service supporting dense, BM25, hybrid RRF, and optional reranking."""

from __future__ import annotations

import threading
import time
from typing import Any

from app.core.logging import get_logger
from app.embeddings.service import EmbeddingService
from app.retrieval.bm25_index import BM25Index
from app.retrieval.reranker import CrossEncoderReranker
from app.vectorstore.chroma_store import ChromaVectorStore

logger = get_logger(__name__)

# Slight preference for authoritative policy & fee schedule chunks over repeated ops boilerplate
_ROLE_PRIORITY_BOOST: dict[str, float] = {
    "core_policy": 1.08,
    "fee_schedule": 1.10,
    "faq_canonical": 1.00,
    "ops_standard_canonical": 0.94,
    "ext_annexure": 0.85,
}


class RetrievalService:
    """Executes configurable semantic/lexical/hybrid retrieval with deduplication and gating."""

    def __init__(
        self,
        *,
        embedding_service: EmbeddingService,
        vector_store: ChromaVectorStore,
        bm25_index: BM25Index | None = None,
        reranker: CrossEncoderReranker | None = None,
        default_strategy: str = "hybrid",
        default_top_k: int = 6,
        candidate_k: int = 18,
        rrf_k: int = 60,
        min_relevance_score: float = 0.35,
        use_reranker: bool = False,
    ):
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.bm25_index = bm25_index or BM25Index()
        self.reranker = reranker
        self.default_strategy = default_strategy
        self.default_top_k = default_top_k
        self.candidate_k = candidate_k
        self.rrf_k = rrf_k
        self.min_relevance_score = min_relevance_score
        self.use_reranker = use_reranker
        self._bm25_lock = threading.Lock()

    def refresh_bm25(self) -> int:
        with self._bm25_lock:
            chunks = self.vector_store.get_all_chunks()
            self.bm25_index.build(chunks)
            return len(chunks)

    def _fuse_rrf(
        self, dense_hits: list[dict[str, Any]], bm25_hits: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        merged: dict[str, dict[str, Any]] = {}
        rrf_scores: dict[str, float] = {}

        for rank, hit in enumerate(dense_hits, start=1):
            cid = hit["chunk_id"]
            merged[cid] = dict(hit)
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (self.rrf_k + rank)

        for rank, hit in enumerate(bm25_hits, start=1):
            cid = hit["chunk_id"]
            if cid not in merged:
                merged[cid] = dict(hit)
                merged[cid]["dense_score"] = 0.0
            else:
                merged[cid]["bm25_score"] = hit.get("bm25_score", 0.0)
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (self.rrf_k + rank)

        fused: list[dict[str, Any]] = []
        for cid, item in merged.items():
            role_boost = _ROLE_PRIORITY_BOOST.get(item.get("content_role", "core_policy"), 1.0)
            item["rrf_score"] = round(rrf_scores[cid] * role_boost, 6)
            # Keep relevance_score grounded in normalized similarity (never confuse RRF rank with confidence)
            dense_s = float(item.get("dense_score", 0.0))
            bm25_s = float(item.get("bm25_score", 0.0))
            item["relevance_score"] = round(max(dense_s, min(1.0, 0.65 * dense_s + 0.35 * bm25_s)), 4)
            item["retrieval_method"] = "hybrid"
            fused.append(item)

        fused.sort(key=lambda x: x["rrf_score"], reverse=True)
        return fused

    def _deduplicate_hits(self, hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen_groups: set[str] = set()
        seen_ids: set[str] = set()
        deduped: list[dict[str, Any]] = []
        for hit in hits:
            cid = hit["chunk_id"]
            if cid in seen_ids:
                continue
            grp = hit.get("duplicate_group_id") or ""
            # Only collapse exact duplicate cluster siblings (keep multi-chunk splits of same unit)
            if grp and grp in seen_groups:
                existing_same = any(
                    d.get("duplicate_group_id") == grp
                    and d.get("section_number") == hit.get("section_number")
                    and d.get("page_number") == hit.get("page_number")
                    for d in deduped
                )
                if not existing_same:
                    continue
            seen_ids.add(cid)
            if grp:
                seen_groups.add(grp)
            deduped.append(hit)
        return deduped

    def retrieve(
        self,
        query: str,
        *,
        strategy: str | None = None,
        top_k: int | None = None,
        category_filter: str | None = None,
        use_reranker: bool | None = None,
        apply_threshold: bool = True,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        active_strategy = strategy or self.default_strategy
        active_top_k = top_k or self.default_top_k
        active_rerank = self.use_reranker if use_reranker is None else use_reranker
        cand_k = max(self.candidate_k, active_top_k * 2)

        dense_hits: list[dict[str, Any]] = []
        bm25_hits: list[dict[str, Any]] = []

        if active_strategy in ("dense", "hybrid"):
            q_vec = self.embedding_service.embed_query(query)
            dense_hits = self.vector_store.query(
                q_vec, top_k=cand_k, category_filter=category_filter
            )

        if active_strategy in ("bm25", "hybrid"):
            if not self.bm25_index.is_ready:
                self.refresh_bm25()
            bm25_hits = self.bm25_index.search(
                query, top_k=cand_k, category_filter=category_filter
            )

        if active_strategy == "dense":
            candidates = dense_hits
        elif active_strategy == "bm25":
            candidates = bm25_hits
        else:
            candidates = self._fuse_rrf(dense_hits, bm25_hits)

        candidates = self._deduplicate_hits(candidates)

        if active_rerank and self.reranker is not None and candidates:
            final_hits = self.reranker.rerank(query, candidates[:cand_k], top_k=active_top_k)
        else:
            final_hits = candidates[:active_top_k]

        max_dense = max((float(h.get("dense_score", h.get("relevance_score", 0.0))) for h in final_hits), default=0.0)
        max_rel = max((float(h.get("relevance_score", 0.0)) for h in final_hits), default=0.0)

        if apply_threshold and final_hits:
            # Filter noisy low-relevance tail while preserving high-signal BM25 matches
            filtered = [
                h
                for h in final_hits
                if float(h.get("dense_score", h.get("relevance_score", 0.0))) >= self.min_relevance_score
                or float(h.get("bm25_score", 0.0)) >= 0.72
            ]
            # If everything falls below threshold, keep empty list to trigger safe abstention
            final_hits = filtered

        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        return {
            "chunks": final_hits,
            "strategy": f"{active_strategy}+rerank" if active_rerank else active_strategy,
            "latency_ms": latency_ms,
            "max_dense_score": round(max_dense, 4),
            "max_relevance_score": round(max_rel, 4),
            "candidate_count": len(candidates),
        }
