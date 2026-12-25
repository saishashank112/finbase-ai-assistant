"""Google Gemini LLM provider implementation using the official google-genai SDK."""

from __future__ import annotations

import time
from collections.abc import Iterator

from app.core.exceptions import ConfigurationError, LLMProviderError
from app.core.logging import get_logger
from app.rag.generators.base import GenerationResult, LLMProvider, estimate_cost_usd

logger = get_logger(__name__)


class GeminiProvider(LLMProvider):
    """Calls Gemini models via `google-genai` with retry, timeout, and token accounting."""

    provider_name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str = "gemini-2.5-flash",
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
    ):
        if not api_key or not api_key.strip():
            raise ConfigurationError(
                "GEMINI_API_KEY is not configured. Set it in backend/.env before generating answers."
            )
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        try:
            from google import genai
            from google.genai import types

            self._types = types
            self._client = genai.Client(
                api_key=api_key.strip(),
                http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000)),
            )
        except Exception as exc:
            raise ConfigurationError(f"Failed to initialize Google Gemini client: {exc}") from exc

    def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_output_tokens: int = 1024,
        json_mode: bool = False,
    ) -> GenerationResult:
        config_kwargs = {
            "system_instruction": system_prompt,
            "temperature": temperature,
            "max_output_tokens": max_output_tokens,
        }
        if json_mode:
            config_kwargs["response_mime_type"] = "application/json"

        config = self._types.GenerateContentConfig(**config_kwargs)
        last_exc: Exception | None = None

        for attempt in range(self.max_retries + 1):
            started = time.perf_counter()
            try:
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=user_prompt,
                    config=config,
                )
                latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
                text = (getattr(response, "text", None) or "").strip()
                if not text:
                    raise LLMProviderError("Gemini returned an empty response.")

                usage = getattr(response, "usage_metadata", None)
                prompt_tok = int(getattr(usage, "prompt_token_count", 0) or 0)
                comp_tok = int(getattr(usage, "candidates_token_count", 0) or 0)
                total_tok = int(getattr(usage, "total_token_count", prompt_tok + comp_tok) or 0)

                return GenerationResult(
                    text=text,
                    provider=self.provider_name,
                    model=self.model_name,
                    prompt_tokens=prompt_tok,
                    completion_tokens=comp_tok,
                    total_tokens=total_tok,
                    estimated_cost_usd=estimate_cost_usd(self.model_name, prompt_tok, comp_tok),
                    latency_ms=latency_ms,
                )
            except LLMProviderError:
                raise
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "Gemini call attempt %d/%d failed: %s",
                    attempt + 1,
                    self.max_retries + 1,
                    type(exc).__name__,
                )
                if attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))

        raise LLMProviderError(f"Gemini generation failed after retries: {last_exc}")

    def stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_output_tokens: int = 1024,
    ) -> Iterator[str]:
        config = self._types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        try:
            for chunk in self._client.models.generate_content_stream(
                model=self.model_name,
                contents=user_prompt,
                config=config,
            ):
                piece = getattr(chunk, "text", None)
                if piece:
                    yield piece
        except Exception as exc:
            raise LLMProviderError(f"Gemini streaming failed: {exc}") from exc
