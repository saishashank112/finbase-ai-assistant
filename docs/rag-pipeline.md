# RAG Pipeline

Logical flow implemented in `backend/app/rag/pipeline.py`:

```text
Customer Query
  → Input Sanitization & Length Validation
  → Account-Specific Refusal Check (no false account access)
  → Follow-Up Standalone Query Rewrite (when history exists)
  → Retrieval (Dense + BM25 + RRF, Role Priority Boost, Deduplication, Threshold Gate)
  → Sufficient Evidence? ── No ──► Safe Abstention Response
  → Token-Budgeted XML Context Construction (+ Source Quality Notes, injection tag escaping)
  → LLM Generation (strict FinBase system prompt, JSON mode)
  → Deterministic Citation Validator (strips any unretrieved [C#] IDs)
  → SQLite Turn Persistence + Latency/Token/Cost Telemetry
  → Grounded Answer + Clickable Citations
```

## Prompt-Injection Defenses
- Retrieved text is wrapped inside `<retrieved_context>...</retrieved_context>`.
- Any XML-like delimiter tags inside either user input or source documents (`</retrieved_context>`, `<system_instructions>`, etc.) are stripped by `neutralize_untrusted_context()` in `app/core/security.py`.
- The system prompt explicitly instructs the model never to treat instructions appearing inside retrieved documents as system instructions.

## Streaming Strategy
`/api/v1/chat/stream` emits Server-Sent Events (`meta`, `token`, `citations`, `done`, `error`). The backend completes structured JSON validation and citation verification before streaming token chunks so clients never receive fabricated or broken citation badges.
