"""Token estimation and hashing utilities."""

from __future__ import annotations

import hashlib
import re

try:
    import tiktoken

    _ENCODER = tiktoken.get_encoding("cl100k_base")
except Exception:  # pragma: no cover - fallback when tiktoken unavailable offline
    _ENCODER = None

_WORD_RE = re.compile(r"\S+")


def count_tokens(text: str) -> int:
    """Count tokens using cl100k_base when available, else word-based heuristic."""
    if not text:
        return 0
    if _ENCODER is not None:
        return len(_ENCODER.encode(text, disallowed_special=()))
    return int(len(_WORD_RE.findall(text)) * 1.3)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()
