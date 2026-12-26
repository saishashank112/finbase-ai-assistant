"""Centralized Sentence-Transformers embedding service.

Ensures documents and queries use the exact same model and compatible vector
dimensions, including BGE asymmetric query prefix handling when applicable.
Optimized for single-process CPU inference with serialized encoding to prevent
concurrent memory spikes on constrained containers.
"""

from __future__ import annotations

import threading
from collections.abc import Sequence

import numpy as np

from app.core.logging import get_logger
from app.core.memory import apply_low_memory_env_defaults, log_memory, release_unused_memory

logger = get_logger(__name__)

_BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class EmbeddingService:
    """Lazy-loading, singleton-per-container, thread-safe local CPU embedding encoder."""

    def __init__(self, model_name: str = "BAAI/bge-small-en-v1.5", batch_size: int = 16):
        self.model_name = model_name
        self.batch_size = max(1, int(batch_size))
        self._model = None
        self._torch = None
        self._dimension: int | None = None
        self._load_lock = threading.Lock()
        # Serialize CPU inference so concurrent requests never multiply PyTorch activation buffers.
        self._infer_lock = threading.Lock()

    def _load_model(self):
        if self._model is not None:
            return self._model
        with self._load_lock:
            if self._model is None:
                apply_low_memory_env_defaults()
                log_memory("before_embedding_load")
                import torch
                from sentence_transformers import SentenceTransformer

                torch.set_num_threads(1)
                try:
                    torch.set_num_interop_threads(1)
                except RuntimeError:
                    # Already initialized in this process
                    pass

                logger.info("Loading embedding model on CPU: %s", self.model_name)
                model = SentenceTransformer(self.model_name, device="cpu")
                model.eval()
                dim_fn = getattr(
                    model, "get_embedding_dimension", model.get_sentence_embedding_dimension
                )
                self._dimension = int(dim_fn())
                self._torch = torch
                self._model = model
                release_unused_memory()
                log_memory(f"after_embedding_load:{self.model_name}")
                logger.info("Loaded %s (dim=%d)", self.model_name, self._dimension)
        return self._model

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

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
        assert self._torch is not None
        with self._infer_lock, self._torch.inference_mode():
            vectors = model.encode(
                list(texts),
                batch_size=self.batch_size,
                normalize_embeddings=True,
                show_progress_bar=False,
                convert_to_numpy=True,
            )
        result = np.asarray(vectors, dtype=np.float32).tolist()
        del vectors
        return result

    def embed_query(self, query: str) -> list[float]:
        model = self._load_model()
        assert self._torch is not None
        formatted = f"{_BGE_QUERY_PREFIX}{query}" if self.is_bge else query
        with self._infer_lock, self._torch.inference_mode():
            vector = model.encode(
                [formatted],
                batch_size=1,
                normalize_embeddings=True,
                show_progress_bar=False,
                convert_to_numpy=True,
            )[0]
        return np.asarray(vector, dtype=np.float32).tolist()
