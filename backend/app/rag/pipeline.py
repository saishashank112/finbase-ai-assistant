"""End-to-end grounded RAG orchestrator with deterministic citation validation."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterator
from typing import Any

from app.core.config import Settings
from app.core.exceptions import ConfigurationError, LLMProviderError
from app.core.logging import get_logger
from app.db.sqlite_store import SQLiteStore
from app.rag.conversation.memory import ConversationMemory
from app.rag.generators.base import LLMProvider
from app.rag.prompts.system_prompts import (
    FINBASE_SYSTEM_PROMPT,
    QUERY_REWRITE_SYSTEM_PROMPT,
    build_context_block,
    build_user_prompt,
)
from app.retrieval.query_processor import process_query
from app.retrieval.service import RetrievalService

logger = get_logger(__name__)

_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_INLINE_CITE_RE = re.compile(r"\[(C\d+)\]")
_ACCOUNT_ACCESS_RE = re.compile(
    r"\b(my account balance|my loan status|my transaction|my card balance|check my account|"
    r"my personal loan approval|am i approved|did my refund arrive|check my kyc status|"
    r"my credit limit|my cibil score)\b",
    re.IGNORECASE,
)

ABSTENTION_TEXT = (
    "I could not find sufficient information in the supplied FinBase knowledge base to answer "
    "this question reliably. For policy details not covered here—or for account-specific "
    "requests—please contact FinBase Support via the app or call 1800-FIN-BASE (1800-346-2273)."
)

ACCOUNT_ACCESS_REFUSAL = (
    "I don't have access to your personal FinBase account, cards, loans, or transaction records, "
    "so I cannot check your individual status or balance. I can, however, explain general FinBase "
    "policies, fees, limits, and timelines from the official knowledge base."
)


def _parse_structured_llm_output(raw_text: str) -> dict[str, Any]:
    """Parse strict JSON output safely, handling occasional Markdown code fences."""
    cleaned = _JSON_FENCE_RE.sub("", raw_text.strip()).strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict) and isinstance(parsed.get("answer"), str):
            return parsed
    except json.JSONDecodeError:
        pass
    # Attempt extracting first JSON object substring
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            if isinstance(parsed, dict) and isinstance(parsed.get("answer"), str):
                return parsed
        except json.JSONDecodeError:
            pass
    # Safe fallback: treat plain text as answer and extract inline [C#] markers
    logger.warning("LLM output did not match strict JSON schema; falling back to inline citation extraction.")
    return {
        "answer": raw_text.strip(),
        "cited_ids": sorted(set(_INLINE_CITE_RE.findall(raw_text))),
        "abstained": False,
        "ambiguity_flagged": False,
        "follow_up_suggestions": [],
    }


def validate_and_build_citations(
    cited_ids: list[str],
    answer_text: str,
    citation_map: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Deterministically verify every citation against actually retrieved chunks.

    Prevents fabricated doc names, fake sections, or invented page numbers.
    Returns (verified_citations, stripped_fake_ids).
    """
    requested = list(dict.fromkeys([*cited_ids, *_INLINE_CITE_RE.findall(answer_text)]))
    verified: list[dict[str, Any]] = []
    fake_ids: list[str] = []

    for cid in requested:
        chunk = citation_map.get(cid)
        if chunk is None:
            fake_ids.append(cid)
            continue
        excerpt = str(chunk.get("text", "")).strip()
        if len(excerpt) > 360:
            excerpt = excerpt[:357].rstrip() + "..."
        verified.append(
            {
                "citation_id": cid,
                "chunk_id": chunk["chunk_id"],
                "source_filename": chunk["source_filename"],
                "document_title": chunk["document_title"],
                "document_code": chunk["document_code"],
                "document_category": chunk["document_category"],
                "section_number": str(chunk["section_number"]),
                "section_title": str(chunk["section_title"]),
                "page_number": int(chunk["page_number"]),
                "page_end": int(chunk.get("page_end", chunk["page_number"])),
                "excerpt": excerpt,
                "relevance_score": float(chunk.get("relevance_score", 0.0)),
                "retrieval_method": str(chunk.get("retrieval_method", "hybrid")),
                "content_role": str(chunk.get("content_role", "core_policy")),
                "data_quality_flags": list(chunk.get("data_quality_flags", [])),
            }
        )
    return verified, fake_ids


class RAGPipeline:
    """Orchestrates query processing, retrieval, grounding, LLM generation, and citation checks."""

    def __init__(
        self,
        *,
        settings: Settings,
        retrieval_service: RetrievalService,
        store: SQLiteStore,
        llm_provider: LLMProvider | None = None,
    ):
        self.settings = settings
        self.retrieval_service = retrieval_service
        self.store = store
        self.memory = ConversationMemory(store, max_turns=settings.max_history_turns)
        self._llm_provider = llm_provider

    def set_llm_provider(self, provider: LLMProvider | None) -> None:
        self._llm_provider = provider

    def _require_llm(self) -> LLMProvider:
        if self._llm_provider is None:
            env_var = "GEMINI_API_KEY" if self.settings.llm_provider == "gemini" else "OPENAI_API_KEY"
            raise ConfigurationError(
                f"LLM generation is unavailable because {env_var} is not configured in backend/.env."
            )
        return self._llm_provider

    def _rewrite_with_llm(self, query: str, history: list[dict[str, str]]) -> str:
        llm = self._require_llm()
        hist_text = "\n".join(
            f"{'Customer' if m['role'] == 'user' else 'Assistant'}: {m['content'][:300]}"
            for m in history[-4:]
        )
        res = llm.generate(
            system_prompt=QUERY_REWRITE_SYSTEM_PROMPT,
            user_prompt=f"Conversation history:\n{hist_text}\n\nFollow-up question: {query}\nStandalone query:",
            temperature=0.0,
            max_output_tokens=120,
            json_mode=False,
        )
        return res.text.strip().strip('"')

    def answer(
        self,
        *,
        query: str,
        conversation_id: str | None = None,
        category_filter: str | None = None,
        retrieval_strategy: str | None = None,
        persist: bool = True,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        started_total = time.perf_counter()
        history = self.memory.get_history(conversation_id) if conversation_id else []

        llm_rewriter = self._rewrite_with_llm if (self._llm_provider is not None and history) else None
        sanitized_query, standalone_query = process_query(
            query,
            max_length=self.settings.max_query_length,
            history=history,
            llm_rewriter=llm_rewriter,
            enable_rewrite=self.settings.enable_query_rewrite,
        )

        # Refuse account-specific queries deterministically without pretending access
        if _ACCOUNT_ACCESS_RE.search(sanitized_query):
            total_ms = round((time.perf_counter() - started_total) * 1000.0, 2)
            result = {
                "query": sanitized_query,
                "standalone_query": standalone_query,
                "answer": ACCOUNT_ACCESS_REFUSAL,
                "citations": [],
                "abstained": True,
                "ambiguity_flagged": False,
                "follow_up_suggestions": [
                    "What is the eligibility criteria for a FinBase Personal Loan?",
                    "How do I report an unauthorized transaction?",
                ],
                "retrieval_strategy": retrieval_strategy or self.settings.retrieval_strategy,
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "estimated_cost_usd": 0.0,
                    "retrieval_latency_ms": 0.0,
                    "generation_latency_ms": 0.0,
                    "total_latency_ms": total_ms,
                    "llm_provider": "",
                    "llm_model": "",
                },
            }
            if persist:
                return self._persist_turn(conversation_id, result, user_id=user_id)
            return result

        # Retrieve authoritative evidence
        retrieval = self.retrieval_service.retrieve(
            standalone_query,
            strategy=retrieval_strategy,
            top_k=self.settings.retrieval_top_k,
            category_filter=category_filter,
            apply_threshold=True,
        )
        chunks = retrieval["chunks"]

        # Safe abstention gate when retrieval yields insufficient evidence
        if not chunks:
            total_ms = round((time.perf_counter() - started_total) * 1000.0, 2)
            result = {
                "query": sanitized_query,
                "standalone_query": standalone_query,
                "answer": ABSTENTION_TEXT,
                "citations": [],
                "abstained": True,
                "ambiguity_flagged": False,
                "follow_up_suggestions": [
                    "What are FinBase Fixed Deposit interest rates?",
                    "What services are explicitly not offered by FinBase?",
                ],
                "retrieval_strategy": retrieval["strategy"],
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "estimated_cost_usd": 0.0,
                    "retrieval_latency_ms": retrieval["latency_ms"],
                    "generation_latency_ms": 0.0,
                    "total_latency_ms": total_ms,
                    "llm_provider": "",
                    "llm_model": "",
                },
            }
            if persist:
                return self._persist_turn(conversation_id, result, user_id=user_id)
            return result

        llm = self._require_llm()
        context_text, citation_map = build_context_block(
            chunks, max_context_tokens=self.settings.max_context_tokens
        )
        user_prompt = build_user_prompt(
            query=sanitized_query,
            context_text=context_text,
            history=history,
        )

        gen = llm.generate(
            system_prompt=FINBASE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=self.settings.llm_temperature,
            max_output_tokens=self.settings.llm_max_output_tokens,
            json_mode=True,
        )
        parsed = _parse_structured_llm_output(gen.text)
        answer_text = parsed["answer"].strip()
        raw_cited_ids = parsed.get("cited_ids") if isinstance(parsed.get("cited_ids"), list) else []
        verified_citations, fake_ids = validate_and_build_citations(
            [str(i) for i in raw_cited_ids], answer_text, citation_map
        )
        if fake_ids:
            logger.warning("Stripped %d unverified citation markers: %s", len(fake_ids), fake_ids)
            for fake in fake_ids:
                answer_text = answer_text.replace(f"[{fake}]", "")

        has_context_anomaly = any(bool(ch.get("data_quality_flags")) for ch in citation_map.values())
        ambiguity_flagged = bool(parsed.get("ambiguity_flagged", False)) or (
            has_context_anomaly and any(
                k in answer_text.lower()
                for k in ("malformed", "ambiguous", "conflict", "discrepanc", "inconsisten", "confirm with")
            )
        )
        follow_ups = [
            str(s).strip()[:140]
            for s in (parsed.get("follow_up_suggestions") or [])[:3]
            if str(s).strip()
        ]
        total_ms = round((time.perf_counter() - started_total) * 1000.0, 2)

        result = {
            "query": sanitized_query,
            "standalone_query": standalone_query,
            "answer": answer_text,
            "citations": verified_citations,
            "abstained": bool(parsed.get("abstained", False)),
            "ambiguity_flagged": ambiguity_flagged,
            "follow_up_suggestions": follow_ups,
            "retrieval_strategy": retrieval["strategy"],
            "usage": {
                "prompt_tokens": gen.prompt_tokens,
                "completion_tokens": gen.completion_tokens,
                "total_tokens": gen.total_tokens,
                "estimated_cost_usd": gen.estimated_cost_usd,
                "retrieval_latency_ms": retrieval["latency_ms"],
                "generation_latency_ms": gen.latency_ms,
                "total_latency_ms": total_ms,
                "llm_provider": gen.provider,
                "llm_model": gen.model,
            },
        }
        if persist:
            return self._persist_turn(conversation_id, result, user_id=user_id)
        return result

    def stream_events(
        self,
        *,
        query: str,
        conversation_id: str | None = None,
        category_filter: str | None = None,
        retrieval_strategy: str | None = None,
        user_id: str | None = None,
    ) -> Iterator[str]:
        """Yield Server-Sent Events (retrieval, token, citations, done, error)."""

        def sse(event: str, data: Any) -> str:
            return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

        try:
            result = self.answer(
                query=query,
                conversation_id=conversation_id,
                category_filter=category_filter,
                retrieval_strategy=retrieval_strategy,
                persist=True,
                user_id=user_id,
            )
            yield sse(
                "meta",
                {
                    "conversation_id": result["conversation_id"],
                    "message_id": result["message_id"],
                    "standalone_query": result["standalone_query"],
                    "retrieval_strategy": result["retrieval_strategy"],
                },
            )
            # Emit answer in smooth chunks so JSON-validated citations stay 100% deterministic
            words = result["answer"].split(" ")
            buf: list[str] = []
            for idx, word in enumerate(words):
                buf.append(word)
                if len(buf) >= 4 or idx == len(words) - 1:
                    chunk_str = " ".join(buf) + ("" if idx == len(words) - 1 else " ")
                    yield sse("token", {"text": chunk_str})
                    buf = []
            yield sse("citations", {"citations": result["citations"]})
            yield sse(
                "done",
                {
                    "abstained": result["abstained"],
                    "ambiguity_flagged": result["ambiguity_flagged"],
                    "follow_up_suggestions": result["follow_up_suggestions"],
                    "usage": result["usage"],
                },
            )
        except (ConfigurationError, LLMProviderError) as exc:
            yield sse("error", {"code": exc.error_code, "message": exc.message})
        except Exception:
            logger.exception("Unexpected streaming error")
            yield sse("error", {"code": "INTERNAL_ERROR", "message": "Streaming failed unexpectedly."})

    def _persist_turn(
        self,
        conversation_id: str | None,
        result: dict[str, Any],
        *,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        cid = self.memory.ensure_session(conversation_id, result["query"], user_id=user_id)
        self.store.add_message(
            conversation_id=cid,
            role="user",
            content=result["query"],
            standalone_query=result["standalone_query"],
        )
        assistant_msg = self.store.add_message(
            conversation_id=cid,
            role="assistant",
            content=result["answer"],
            standalone_query=result["standalone_query"],
            citations=result["citations"],
            abstained=result["abstained"],
            ambiguity_flagged=result["ambiguity_flagged"],
            follow_up_suggestions=result["follow_up_suggestions"],
            usage=result["usage"],
        )
        result["conversation_id"] = cid
        result["message_id"] = assistant_msg["message_id"]
        return result
