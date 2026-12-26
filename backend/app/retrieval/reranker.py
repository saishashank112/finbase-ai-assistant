"""Optional Cross-Encoder reranker evaluated against RRF baseline."""

from __future__ import annotations

import math
import threading
from typing import Any

from app.core.logging import get_logger
from app.core.memory import apply_low_memory_env_defaults, log_memory

logger = get_logger(__name__)


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x))))


class CrossEncoderReranker:
    """Lazy-loading, CPU-only Cross-Encoder reranker (disabled by default)."""

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model_name = model_name
        self._model = None
        self._torch = None
        self._load_lock = threading.Lock()
        self._infer_lock = threading.Lock()

    def _load(self):
        if self._model is not None:
            return self._model
        with self._load_lock:
            if self._model is None:
                apply_low_memory_env_defaults()
                import torch
                from sentence_transformers import CrossEncoder

                torch.set_num_threads(1)
                logger.info("Loading reranker model on CPU: %s", self.model_name)
                self._model = CrossEncoder(self.model_name, device="cpu")
                self._torch = torch
                log_memory(f"after_reranker_load:{self.model_name}")
        return self._model

    def rerank(
        self, query: str, candidates: list[dict[str, Any]], *, top_k: int = 6
    ) -> list[dict[str, Any]]:
        if not candidates:
            return []
        model = self._load()
        assert self._torch is not None
        pairs = [(query, c.get("embedding_text") or c.get("text", "")) for c in candidates]
        with self._infer_lock, self._torch.inference_mode():
            raw_scores = model.predict(pairs, batch_size=8, show_progress_bar=False)

        reranked: list[dict[str, Any]] = []
        for cand, score in zip(candidates, raw_scores, strict=False):
            item = dict(cand)
            ce_prob = round(_sigmoid(float(score)), 4)
            item["reranker_score"] = ce_prob
            item["relevance_score"] = ce_prob
            item["retrieval_method"] = f"{item.get('retrieval_method', 'hybrid')}+rerank"
            reranked.append(item)

        reranked.sort(key=lambda x: x["reranker_score"], reverse=True)
        return reranked[:top_k]
