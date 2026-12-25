"""Factory selecting the configured LLM provider cleanly from Settings."""

from __future__ import annotations

from app.core.config import Settings
from app.core.exceptions import ConfigurationError
from app.rag.generators.base import LLMProvider
from app.rag.generators.gemini_provider import GeminiProvider
from app.rag.generators.openai_provider import OpenAIProvider


def create_llm_provider(settings: Settings) -> LLMProvider:
    """Instantiate the configured LLM provider or raise a clear ConfigurationError."""
    if settings.llm_provider == "gemini":
        if not settings.is_llm_configured:
            raise ConfigurationError(
                "GEMINI_API_KEY is missing in backend/.env. "
                "Add a valid Google Gemini API key or switch LLM_PROVIDER=openai with OPENAI_API_KEY."
            )
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model_name=settings.gemini_model,
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
        )

    if settings.llm_provider == "openai":
        if not settings.is_llm_configured:
            raise ConfigurationError(
                "OPENAI_API_KEY is missing in backend/.env. "
                "Add a valid OpenAI API key or switch LLM_PROVIDER=gemini with GEMINI_API_KEY."
            )
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model_name=settings.openai_model,
            timeout_seconds=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
        )

    raise ConfigurationError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")
