"""OpenAI LLM provider implementation using the official openai SDK."""

from __future__ import annotations

import time
from collections.abc import Iterator

from app.core.exceptions import ConfigurationError, LLMProviderError
from app.core.logging import get_logger
from app.rag.generators.base import GenerationResult, LLMProvider, estimate_cost_usd

logger = get_logger(__name__)


class OpenAIProvider(LLMProvider):
    """Calls OpenAI Chat Completions with retry, timeout, and token accounting."""

    provider_name = "openai"

    def __init__(
        self,
        *,
        api_key: str,
        model_name: str = "gpt-4o-mini",
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
    ):
        if not api_key or not api_key.strip():
            raise ConfigurationError(
                "OPENAI_API_KEY is not configured. Set it in backend/.env before generating answers."
            )
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        try:
            from openai import OpenAI

            self._client = OpenAI(
                api_key=api_key.strip(),
                timeout=timeout_seconds,
                max_retries=max_retries,
            )
        except Exception as exc:
            raise ConfigurationError(f"Failed to initialize OpenAI client: {exc}") from exc

    def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_output_tokens: int = 1024,
        json_mode: bool = False,
    ) -> GenerationResult:
        kwargs = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_output_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        started = time.perf_counter()
        try:
            response = self._client.chat.completions.create(**kwargs)
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            text = (response.choices[0].message.content or "").strip()
            if not text:
                raise LLMProviderError("OpenAI returned an empty response.")

            usage = response.usage
            prompt_tok = int(getattr(usage, "prompt_tokens", 0) or 0)
            comp_tok = int(getattr(usage, "completion_tokens", 0) or 0)
            total_tok = int(getattr(usage, "total_tokens", prompt_tok + comp_tok) or 0)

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
            logger.warning("OpenAI generation failed: %s", type(exc).__name__)
            raise LLMProviderError(f"OpenAI generation failed: {exc}") from exc

    def stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
        max_output_tokens: int = 1024,
    ) -> Iterator[str]:
        try:
            stream = self._client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_output_tokens,
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta
        except Exception as exc:
            raise LLMProviderError(f"OpenAI streaming failed: {exc}") from exc
