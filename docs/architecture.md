# System Architecture

FinBase AI Assistant separates ingestion, retrieval/generation, persistence, and presentation into clean modules across a monorepo (`backend/` + `frontend/`).

```mermaid
flowchart LR
    subgraph Client["Frontend (React + TypeScript + Vite)"]
        UI["Chat UI + Citations Drawer"]
        KB["Knowledge Base Audit View"]
        EVALUI["Evaluation Dashboard"]
    end

    subgraph API["Backend (FastAPI + Pydantic v2)"]
        SEC["CORS / Rate Limit / Body Size / Admin Key"]
        ROUTES["REST + SSE Endpoints (/api/v1/*)"]
        CONV["SQLite Conversation & Feedback Store"]
        RAG["RAG Pipeline & Citation Validator"]
        RET["Hybrid Retrieval (Dense + BM25 + RRF)"]
        LLM["LLM Provider Abstraction (Gemini / OpenAI)"]
        EVAL["Evaluation Runner"]
    end

    subgraph Storage["Data & Local ML"]
        DOCS["6 Official PDFs (152 pages)"]
        PROC["Processed JSONL + Audit Reports"]
        EMB["Sentence-Transformers (bge-small-en-v1.5)"]
        CHROMA["ChromaDB Persistent Store"]
    end

    UI -->|REST / SSE| SEC --> ROUTES
    KB --> SEC
    EVALUI --> SEC
    ROUTES --> CONV
    ROUTES --> RAG
    ROUTES --> EVAL
    RAG --> RET --> EMB
    RET --> CHROMA
    RAG --> LLM
    DOCS --> PROC --> EMB --> CHROMA
    EVAL --> RAG
```

## Key Architectural Principles

1. **Zero Silent Data Mutation:** Original PDFs under `backend/data/documents/` are untouched. Currency glyph fixes (`■` → `₹`), duplicate template clusters, missing ToC sections, malformed numbers, and conflicting policies are logged in JSON audit reports.
2. **Retrieval Before Generation:** Conversation history aids follow-up query rewriting, never replaces fresh retrieval from authoritative chunks.
3. **Deterministic Grounding Controls:** An evidence-sufficiency gate abstains before calling the LLM on unsupported queries, and a post-generation validator strips any citation ID not present in the turn's retrieved context.
4. **Provider-Agnostic LLM Layer:** `LLMProvider` (`gemini_provider.py`, `openai_provider.py`) lets operators swap models purely via `backend/.env`.
5. **Reproducible Local ML:** Embeddings run locally via Sentence-Transformers (`BAAI/bge-small-en-v1.5`), and ChromaDB stores `embedding_model`, `embedding_dimension`, and chunk strategy version metadata to prevent incompatible vector mixing.
