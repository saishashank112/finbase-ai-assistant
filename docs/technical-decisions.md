# Technical Decisions & Trade-offs

| Area | Selected | Alternatives Considered | Why Chosen | Trade-offs / Limitations |
|---|---|---|---|---|
| Python Runtime | Python 3.12 (`uv`) | System Python 3.14.5 | Reliable wheels for PyTorch, ChromaDB, PyMuPDF | Requires separate venv via `uv` |
| PDF Extraction | PyMuPDF + `pdfplumber` | `pypdf`, Unstructured | Accurate table bbox exclusion + multi-page stitching | Slightly slower ingestion vs text-only extraction |
| Duplicate Handling | Canonical-only indexing + full lineage report | Naive index-all | Prevents 90% boilerplate/FAQ flooding top-K slots | Requires careful template fingerprinting |
| Embeddings | `BAAI/bge-small-en-v1.5` (384-d, local) | OpenAI `text-embedding-3-small`, `all-MiniLM-L6-v2` | Strong MTEB retrieval, zero API cost, fast CPU inference | Larger first cold download (~130 MB) |
| Vector Store | ChromaDB persistent local | FAISS, Qdrant, pgvector | Native metadata filtering, persistent HNSW, zero external server | Single-node disk persistence (mitigated via Docker volume / Render disk) |
| Retrieval | Hybrid (Dense + BM25 + RRF) | Dense-only, BM25-only | Combines semantic recall with exact FinTech code/number matching | Small extra RAM for BM25 index |
| LLM Layer | `LLMProvider` abstraction (Gemini + OpenAI) | Hardcoded LangChain chain | Zero vendor lock-in, explicit timeout/retry/token tracking | External API key required for answer generation |
| Persistence | SQLite (WAL mode) | PostgreSQL, in-memory | Zero infra, survives restarts, trivial migration path | Single-writer concurrency suitable for demo/small teams |
| Frontend | React 18 + TS + Vite + Tailwind | Next.js | Fast decoupled SPA for Vercel + clean REST/SSE integration | No SSR needed for internal/support chat app |
| Citation UX | Post-generation validator + native `<dialog>` drawer | Raw LLM text citations | Guarantees zero fabricated doc/section/page badges | Slight delay before SSE starts streaming tokens |
