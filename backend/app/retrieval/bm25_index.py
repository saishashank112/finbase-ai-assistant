"""BM25 lexical retrieval index preserving FinTech codes, numbers, and symbols."""

from __future__ import annotations

import re
import threading
from typing import Any

from rank_bm25 import BM25Okapi

# Preserve identifiers like U69, 15G, 15H, 2FA, PL-MICRO, 720, T+2, 3.49%
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.\-+][a-z0-9]+)*%?")
_STOPWORDS = frozenset(
    {
        "the", "is", "at", "which", "on", "a", "an", "and", "or", "for", "to", "of", "in",
        "with", "by", "from", "as", "are", "was", "were", "be", "been", "this", "that",
        "it", "i", "my", "me", "we", "you", "your", "do", "does", "can", "will", "if",
        "what", "when", "where", "how", "who", "much", "many", "about", "there", "have",
    }
)


def tokenize_fintech(text: str) -> list[str]:
    lowered = text.lower().replace("₹", " inr ")
    tokens = _TOKEN_RE.findall(lowered)
    return [t for t in tokens if len(t) > 1 and t not in _STOPWORDS or any(c.isdigit() for c in t)]


class BM25Index:
    """In-memory BM25Okapi index synchronized with canonical chunks."""

    def __init__(self, chunks: list[dict[str, Any]] | None = None):
        self._chunks: list[dict[str, Any]] = []
        self._bm25: BM25Okapi | None = None
        self._lock = threading.Lock()
        if chunks:
            self.build(chunks)

    def build(self, chunks: list[dict[str, Any]]) -> None:
        with self._lock:
            corpus: list[list[str]] = []
            slim_chunks: list[dict[str, Any]] = []
            for ch in chunks:
                source_text = ch.get("embedding_text") or ch.get("text", "")
                corpus.append(tokenize_fintech(source_text))
                # Drop duplicate embedding_text copy after tokenizing to halve in-memory text.
                slim = dict(ch)
                slim.pop("embedding_text", None)
                slim_chunks.append(slim)
            self._chunks = slim_chunks
            self._bm25 = BM25Okapi(corpus) if corpus else None

    @property
    def is_ready(self) -> bool:
        return self._bm25 is not None and len(self._chunks) > 0

    def search(
        self,
        query: str,
        *,
        top_k: int = 12,
        category_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        if not self._bm25 or not self._chunks:
            return []
        q_tokens = tokenize_fintech(query)
        if not q_tokens:
            return []

        raw_scores = self._bm25.get_scores(q_tokens)
        max_score = float(max(raw_scores)) if len(raw_scores) else 0.0
        if max_score <= 0.0:
            return []

        ranked_idx = sorted(range(len(raw_scores)), key=lambda i: raw_scores[i], reverse=True)
        hits: list[dict[str, Any]] = []
        for idx in ranked_idx:
            score = float(raw_scores[idx])
            if score <= 0.0:
                break
            ch = self._chunks[idx]
            if category_filter and ch.get("document_category") != category_filter:
                continue
            norm = min(1.0, score / max_score)
            hit = dict(ch)
            hit["bm25_score"] = round(norm, 4)
            hit["relevance_score"] = round(norm, 4)
            hit["retrieval_method"] = "bm25"
            hits.append(hit)
            if len(hits) >= top_k:
                break
        return hits
