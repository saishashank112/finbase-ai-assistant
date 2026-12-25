"""Centralized Sentence-Transformers embedding service.

Ensures documents and queries use the exact same model and compatible vector
dimensions, including BGE asymmetric query prefix handling when applicable.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence

import numpy as np

from app.core.logging import get_logger

logger = get_logger(__name__)

_BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class EmbeddingService:
    """Lazy-loading, thread-safe local embedding encoder."""

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5", batch_size: int = 32):
        self.model_name = model_name
        self.batch_size = batch_size
        self._model = None
        self._dimension: int | None = None
        self._lock = threading.Lock()

    def _load_model(self):
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading embedding model: %s", self.model_name)
                model = SentenceTransformer(self.model_name)
                dim_fn = getattr(model, "get_embedding_dimension", model.get_sentence_embedding_dimension)
                self._dimension = int(dim_fn())
                self._model = model
                logger.info("Loaded %s (dim=%d)", self.model_name, self._dimension)
        return self._model

    @property
    def dimension(self) -> int:
        if self._dimension is None:
            self._load_model()
        assert self._dimension is not None
        return self._dimension

    @property
    def is_bge(self) -> bool:
        return "bge-" in self.model_name.lower()

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load_model()
        vectors = model.encode(
            list(texts),
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype=np.float32).tolist()

    def embed_query(self, query: str) -> list[float]:
        model = self._load_model()
        formatted = f"{_BGE_QUERY_PREFIX}{query}" if self.is_bge else query
        vector = model.encode(
            [formatted],
            batch_size=1,
            normalize_embeddings=True,
            show_progress_bar=False,
        )[0]
        return np.asarray(vector, dtype=np.float32).tolist()
