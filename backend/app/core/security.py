"""Security utilities: input sanitization, prompt-injection defense, admin auth."""

from __future__ import annotations

import hmac
import re

from app.core.exceptions import AuthorizationError, InputValidationError

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_PROMPT_INJECTION_MARKERS = re.compile(
    r"(</?\s*(?:retrieved_context|system_instructions|assistant|developer)\s*>)",
    re.IGNORECASE,
)


def sanitize_user_query(query: str, max_length: int = 2000) -> str:
    """Validate and clean customer input before retrieval/prompt construction."""
    if query is None:
        raise InputValidationError("Query must not be empty.")
    cleaned = _CONTROL_CHARS.sub("", query).strip()
    if not cleaned:
        raise InputValidationError("Query must not be blank.")
    if len(cleaned) > max_length:
        raise InputValidationError(
            f"Query exceeds maximum permitted length of {max_length} characters."
        )
    # Neutralize fake XML delimiters inside user input
    cleaned = _PROMPT_INJECTION_MARKERS.sub("", cleaned)
    return cleaned


def neutralize_untrusted_context(text: str) -> str:
    """Escape delimiter tags appearing inside retrieved documents to prevent prompt injection."""
    return _PROMPT_INJECTION_MARKERS.sub("[REMOVED_TAG]", text)


def verify_admin_api_key(provided_key: str | None, configured_key: str) -> None:
    """Verify administrative API key using constant-time comparison."""
    secret = (configured_key or "").strip()
    if not secret or secret == "change-me-to-a-strong-random-secret":
        raise AuthorizationError(
            "Administrative endpoints are disabled because ADMIN_API_KEY is not configured.",
            status_code=403,
        )
    if not provided_key or not hmac.compare_digest(provided_key.strip(), secret):
        raise AuthorizationError("Invalid or missing X-Admin-API-Key header.")
