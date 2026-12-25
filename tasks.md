# FinBase AI Assistant — Project Tasks

Status legend: `Not Started` | `In Progress` | `Blocked` | `Completed`

| # | Milestone | Description | Status | Dependencies | Acceptance Criteria |
|---|---|---|---|---|---|
| 1 | Project Architecture | Analyze assignment brief, inspect all 6 PDFs (152 pages), flag data defects, design architecture & tech stack | Completed | None | Implementation plan approved |
| 2 | Repository Initialization | Initialize git, create monorepo folders, copy 6 PDFs to `backend/data/documents/`, add `.gitignore`, `LICENSE`, `tasks.md` | Completed | #1 | Clean repo, original PDFs preserved untouched |
| 3 | Backend Setup | Python 3.12 venv via `uv`, `requirements.txt`, FastAPI scaffold, config validation, logging, security, SQLite store, `.env.example` | Completed | #2 | `verify_environment.py` READY, `/api/v1/health` tested |
| 4 | Frontend Setup | React + Vite + TypeScript + Tailwind CSS + React Router + Lucide + Vitest + FinBase design tokens | Completed | #2 | `tsc`, `vitest`, and `vite build` pass |
| 5 | Document Ingestion | Dual parser (`PyMuPDF` + `pdfplumber`), multi-page table stitcher, heading/section parser, DOCX loader | Completed | #3 | All 6 PDFs (152 pages) & 97 tables extracted into `processed/raw/` |
| 6 | Text Preprocessing | Logged `■`/`I`/`n`→`₹` normalization (950 fixes), Markdown cleanup, anomaly detector (11 flags), duplicate clustering (707 units / 71 clusters) | Completed | #5 | `inventory.json`, `duplicate_report.json`, `data_quality_report.json` verified |
| 7 | Chunking | Structure-aware chunker (section, atomic+linearized tables, atomic FAQs) with rich metadata & `content_role` | Completed | #6 | 142 clean canonical chunks verified in `chunks.jsonl` |
| 8 | Embeddings | Centralized Sentence-Transformers embedding service (`BAAI/bge-small-en-v1.5`, 384-d) with batching & BGE prefix | Completed | #7 | Deterministic 384-d local embeddings generated |
| 9 | ChromaDB | Persistent ChromaDB store, idempotent content-hash upsert, model-version guard, re-index support | Completed | #8 | Re-run verified: `0 upserted, 142 unchanged, 0 stale` |
| 10 | Retrieval | Dense search, FinTech-aware BM25 index, Hybrid RRF fusion, optional Cross-Encoder reranker, role priority & dedup | Completed | #9 | Ablation verified: Hybrid **0.980 MRR**, 98% R@3 |
| 11 | LLM Integration | Config-driven provider abstraction (`Gemini` + `OpenAI`), timeout/retry/token tracking, missing-key validation | Completed | #3 | Mock/error unit tests pass; live key pending user `.env` |
| 12 | Grounded Generation | Strict system prompt, prompt-injection delimiters, token-budgeted context, abstention gate, anomaly warnings | Completed | #10, #11 | Integration tests pass for abstention & account refusal |
| 13 | Citations | Deterministic post-generation citation validator + clickable doc/section/page/excerpt payload | Completed | #12 | Verified `[C99]` fake ID stripped in integration tests |
| 14 | Conversation Memory | SQLite conversation persistence, isolated `conversation_id`, standalone query rewriting for follow-ups | Completed | #12 | Multi-turn persistence & follow-up retrieval tested |
| 15 | Frontend Integration | Chat UI, SSE streaming, `<dialog>` Citations drawer, Feedback, History, Knowledge Base page, Evaluation Dashboard, Settings | Completed | #4, #13, #14 | Built & unit-tested; responsive tables & accessible controls |
| 16 | Evaluation | 54-question verified golden dataset, Recall@K/Precision@K/MRR ablation saved to JSON; live `mode=full` awaits LLM API key | Completed | #13, #14 | Real retrieval metrics saved; zero fabricated LLM scores |
| 17 | Testing | 15 backend pytest tests + 3 frontend Vitest tests executed and passing | Completed | #15, #16 | All unit/integration/FE tests green |
| 18 | Security Review | Secret scan, CORS, rate limiting, body size limits, admin API key auth, safe errors, prompt-injection defense | Completed | #17 | Admin routes return 401 without key; zero secrets committed |
| 19 | Deployment | `Dockerfile`, `docker-compose.yml`, `render.yaml`, `frontend/vercel.json`, `.github/workflows/ci.yml` | Blocked | #18 | Configs ready; **live public URL requires user hosting credentials & LLM API key** |
| 20 | README & Documentation | Complete `README.md` + 9 guides in `docs/` matching actual implemented system & real eval numbers | Completed | #19 | Accurate docs reflecting real benchmarks & caveats |
| 21 | 5-Min Video Preparation | Concise interview demo script, talking points, and recommended live Q&As in `docs/demo-script.md` | Completed | #20 | Script ready; live walkthrough verification awaits user LLM API key |
