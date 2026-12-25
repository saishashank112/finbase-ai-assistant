# FinBase AI Assistant

An AI-powered FinTech Customer Support Assistant using **Retrieval-Augmented Generation (RAG)**.

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)](#testing)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](#prerequisites)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](#technology-stack)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react&logoColor=black)](#technology-stack)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## 2. Project Overview

Financial customer support requires exact policy terms — interest rates, transaction limits, cooling periods, fees, eligibility thresholds, and regulatory rules. A generic LLM chatbot trained on public web data can hallucinate outdated figures, omit exceptions, or cite non-existent policies.

**FinBase AI Assistant** solves this with a grounded **Retrieval-Augmented Generation (RAG)** architecture backed exclusively by the six official FinBase knowledge-base PDFs (152 pages total):

- **Evidence-first retrieval:** Every factual question retrieves the most relevant canonical policy chunks using Hybrid retrieval (`ChromaDB` dense embeddings + FinTech-aware `BM25` + Reciprocal Rank Fusion).
- **Grounded generation:** Retrieved excerpts are passed inside strict XML-delimited context blocks to a configurable LLM (`Google Gemini` or `OpenAI`) with explicit anti-hallucination and abstention instructions.
- **Verified citations:** Post-generation citation validation strips any unretrieved `[C#]` IDs and links every displayed source back to its exact document title, section number, page number, and supporting excerpt.
- **Data-quality transparency:** Known defects inside the supplied PDFs (corrupted currency glyphs, duplicate FAQ/boilerplate clusters, malformed figures, and conflicting cross-references) are audited and surfaced rather than silently rewritten.

---

## 3. Key Features

Implemented in this repository:

- **AI-Powered Financial Support (`/ask`):** Two-column customer chat interface with SSE streaming responses, inline citation pills, right-rail *Sources & References*, *Related Questions*, copy/helpful feedback controls, and *Save Answer* bookmarking.
- **Retrieval-Augmented Generation (RAG) Pipeline:** Query sanitization, contextual follow-up rewriting, hybrid retrieval, evidence-sufficiency gating, prompt-injection neutralization, structured generation, and post-generation citation verification.
- **PDF Document Ingestion:** Dual `PyMuPDF` + `pdfplumber` extractor preserving headings, section numbers, page numbers, atomic FAQs, and Markdown + row-linearized tables.
- **Document Cleaning & Preprocessing:** Logs and restores corrupted INR currency glyphs (`■` / `I` / `n` → `₹`: **950 restorations** across 6 PDFs), normalizes whitespace, clusters **707 duplicate units** across **71 clusters** without deleting original provenance, and flags missing Table-of-Contents body sections and malformed source figures.
- **Structure-Aware Text Chunking:** Splits by document/section/subsection/table boundaries (`chunk_size_tokens=600`, `chunk_overlap_tokens=90`) to avoid breaking financial rules mid-statement.
- **Sentence Transformer Embeddings:** Local `BAAI/bge-small-en-v1.5` (384 dimensions) model with batch encoding and centralized index metadata checks.
- **ChromaDB Vector Storage:** Persistent vector storage with safe idempotent re-ingestion (`upserted_chunks: 0, skipped_unchanged: 142` on re-run) and model-mismatch protection.
- **BM25 Keyword Retrieval:** FinTech-aware lexical index (`rank-bm25`) preserving policy codes, tax forms, slabs, and `₹` figures.
- **Hybrid Retrieval with Reciprocal Rank Fusion (RRF):** Combines dense cosine similarity and BM25 rankings with configurable strategy selection (`hybrid` | `dense` | `bm25`) and role weighting.
- **Source References & Citations:** Clickable citations opening a native `<dialog>` source inspector drawer with document code, section, page, retrieval method, relevance score, excerpt, and quality flags.
- **Authentication & Customer Dashboard:** Real backend signup/signin/signout using `PBKDF2-HMAC-SHA256` password hashing and HttpOnly session cookies (plus Bearer token support), route guards, user-scoped `/dashboard` stats computed strictly from SQLite records, 7-day activity chart, and `/settings` profile view.
- **Conversation Management (`/conversations`):** Persistent SQLite chat history with user isolation, search, delete, and a dedicated **Saved Answers** tab.
- **Knowledge Base Interface (`/knowledge-base`):** Search/filter/sort across all 6 official PDFs, **All Documents** and **Data Quality Audit** tabs, real inline **View** & **Download** PDF endpoints protected against path traversal.
- **Support Topics (`/support-topics`):** Six domain cards linking directly into filtered Ask FinBase queries and policy documents.
- **Feedback Functionality (`/feedback`):** Thumbs-up / thumbs-down ratings persisted per message with a dedicated user feedback history page.
- **RAG Evaluation Dashboard (`/evaluation`):** Displays real saved benchmark runs from the 54-question golden dataset with no fabricated scores.
- **Responsive Public & Workspace UI:** Public landing page (`/`), `/signup`, `/signin`, desktop sidebar + mobile slide-out drawer across all dashboard views.

---

## 4. Screenshots

> Screenshots have not yet been exported into `docs/screenshots/`. To add them after running the app locally, save PNG/JPG captures into `docs/screenshots/` and uncomment the Markdown image links below.

| View | Route | Placeholder Path |
|---|---|---|
| Landing Page | `/` | `docs/screenshots/landing-page.png` |
| Sign Up | `/signup` | `docs/screenshots/signup.png` |
| Sign In | `/signin` | `docs/screenshots/signin.png` |
| Customer Dashboard | `/dashboard` | `docs/screenshots/dashboard.png` |
| Ask FinBase Chat | `/ask` | `docs/screenshots/ask-finbase.png` |
| Knowledge Base | `/knowledge-base` | `docs/screenshots/knowledge-base.png` |
| Evaluation Dashboard | `/evaluation` | `docs/screenshots/evaluation.png` |

---

## 5. Technology Stack

Verified directly from `frontend/package.json` and `backend/requirements*.txt`:

### Frontend (`frontend/`)
- **React** `^18.3.1` & **React Router DOM** `^7.1.1`
- **TypeScript** `^5.7.2`
- **Vite** `^6.0.6`
- **Tailwind CSS** `^3.4.17`
- **Lucide React** `^0.469.0`
- **React Markdown** `^9.0.1` + **remark-gfm** `^4.0.0`

### Backend (`backend/`)
- **Python** `>=3.11` (developed & verified on Python `3.12.13`)
- **FastAPI** `>=0.115.0,<1.0.0` & **Uvicorn** `>=0.32.0,<1.0.0`
- **Pydantic** `>=2.9.0,<3.0.0` & **pydantic-settings** `>=2.6.0,<3.0.0`
- **slowapi** `>=0.1.9,<1.0.0` (rate limiting) & **httpx** `>=0.27.0,<1.0.0`
- **SQLite** (WAL mode via stdlib `sqlite3`) for users, sessions, conversations, saved answers, feedback, and evaluation runs

### AI / ML & Retrieval
- **Sentence Transformers** `>=3.3.0,<6.0.0` with **`BAAI/bge-small-en-v1.5`** (384-d)
- **BM25** (`rank-bm25>=0.2.2,<1.0.0`)
- **Hybrid Retrieval** using **Reciprocal Rank Fusion (RRF)** (`rrf_k=60`)
- **Google Gemini SDK** (`google-genai>=1.0.0,<3.0.0`, default model `gemini-2.5-flash`)
- **OpenAI SDK** (`openai>=1.55.0,<3.0.0`, optional alternative `gpt-4o-mini`)

### Vector Database
- **ChromaDB** `>=0.5.20,<1.1.0` (persistent local storage)

### Document Processing
- **PyMuPDF** (`pymupdf>=1.24.10,<2.0.0`)
- **pdfplumber** (`pdfplumber>=0.11.4,<1.0.0`)
- **python-docx** (`>=1.1.2,<2.0.0`)
- **tiktoken** (`>=0.8.0,<1.0.0`)

### Testing & Quality
- **Pytest** `>=8.3.0,<10.0.0` & **pytest-asyncio** `>=0.24.0,<2.0.0`
- **Ruff** `>=0.7.0,<1.0.0`
- **Vitest** `^2.1.8` & **React Testing Library** `^16.1.0`
- **TypeScript** (`tsc --noEmit`)

### Infrastructure
- **Docker** & **Docker Compose**
- **GitHub Actions** (`.github/workflows/ci.yml`)
- Deployment manifests: `render.yaml` (Render backend) and `frontend/vercel.json` (Vercel frontend)

---

## 6. System Architecture

### Runtime RAG Query Architecture

```mermaid
flowchart LR
    U[Customer] --> FE[React + Vite + TS Frontend]
    FE -->|REST / SSE| API[FastAPI Backend]
    API --> QP[Query Processing & Rewrite]
    QP --> RET[Hybrid Retrieval + RRF]
    RET --> CHROMA[(ChromaDB Dense)]
    RET --> BM25[(BM25 Lexical)]
    CHROMA --> CTX[Context Assembly & Anomaly Notes]
    BM25 --> CTX
    CTX --> LLM[LLM Provider: Gemini / OpenAI]
    LLM --> VAL[Citation Validator & Grounded Response]
    VAL --> CIT[Source Citations]
    CIT --> FE
    VAL --> DB[(SQLite Store)]
```

### Document Ingestion Architecture

```mermaid
flowchart LR
    PDF[6 Official FinBase PDFs] --> EXT[PyMuPDF + pdfplumber Extraction]
    EXT --> CLN[Cleaning, INR Fix & Duplicate Audit]
    CLN --> CHK[Structure-Aware Chunking]
    CHK --> META[Metadata Enrichment]
    META --> EMB[bge-small-en-v1.5 Embeddings]
    EMB --> IDX[(ChromaDB Indexing)]
```

For deep dives, see:
- [docs/architecture.md](docs/architecture.md)
- [docs/rag-pipeline.md](docs/rag-pipeline.md)
- [docs/data-processing.md](docs/data-processing.md)
- [docs/retrieval-strategy.md](docs/retrieval-strategy.md)
- [docs/technical-decisions.md](docs/technical-decisions.md)

---

## 7. RAG Pipeline Explanation

| Stage | Implementation & Verified Configuration |
|---|---|
| **Document Ingestion** | Discovers 6 PDFs in `backend/data/documents/`, validates format & SHA-256 checksums, writes audit reports to `backend/data/processed/`. |
| **PDF Extraction** | `PyMuPDF` extracts ordered prose/headings/pages; `pdfplumber` extracts structured tables with headers intact. Multi-page tables stitch without merging repeated headers. |
| **Text Preprocessing** | Restores corrupted INR glyphs (`(?:■(?=\s*\d)|(?<![A-Za-z0-9])[In](?=\d))` → `₹`, 950 fixes), normalizes whitespace, clusters duplicates across 71 clusters without silent deletion, and preserves malformed figures verbatim. |
| **Chunking Strategy** | Structure-aware (`structure-v1`), `chunk_size_tokens=600`, `chunk_overlap_tokens=90`, splitting along section/subsection/FAQ/table boundaries. |
| **Embedding Generation** | `BAAI/bge-small-en-v1.5` (384 dimensions, `embedding_batch_size=32`), shared across document indexing and query embedding. |
| **Vector Storage** | Persistent `ChromaDB` collection `finbase_knowledge_base`; tracks model name, dimension, and chunking version to prevent mixing incompatible vectors. |
| **Dense Retrieval** | Normalized cosine similarity search over canonical chunks (`retrieval_candidate_k=18`). |
| **BM25 Retrieval** | `BM25Okapi` with a FinTech-aware tokenizer preserving tokens like `U69`, `15G`, `MAD`, `PL-MICRO`, `T+2`, and `₹` figures. |
| **Hybrid Retrieval & RRF** | Fuses dense & BM25 ranked lists via Reciprocal Rank Fusion (`rrf_k=60`, `retrieval_top_k=6`) with role-priority weighting (`fee_schedule`, `core_policy`, `faq_canonical`). |
| **Context Construction** | Token-bounded (`max_context_tokens=3600`) XML-delimited context blocks embedding `[C#]` IDs, document/section/page metadata, and `[SOURCE QUALITY NOTE]` anomaly flags. |
| **Prompt Engineering** | Central system prompt prohibiting invented rates/fees/limits, forbidding personalized advice or fake account checks, enforcing abstention on missing evidence, and ignoring instructions inside retrieved chunks. |
| **LLM Generation** | Provider-agnostic factory supporting **Google Gemini** (`gemini-2.5-flash`, `temperature=0.1`, `max_output_tokens=1024`) and **OpenAI** (`gpt-4o-mini`) with retries, timeouts, and token/cost accounting. |
| **Citation Generation** | Extracts `[C#]` tags, verifies each against the actual retrieved chunk set, drops any fabricated reference, and returns structured metadata + supporting excerpts. |
| **Hallucination Mitigation** | Combines pre-LLM relevance/evidence checks, deterministic account-access refusal, XML prompt-injection sanitization, low temperature (`0.1`), and post-generation citation verification. |

---

## 8. Knowledge Base

All six supplied PDFs reside unmodified under `backend/data/documents/`. Counts below are verified verbatim against `backend/data/processed/inventory.json` and `ingestion_report.json`:

| Filename | Document Title | Code | Category | Pages | Canonical Chunks | Duplicate Units | Tables | `₹` Restored | Missing ToC Sections |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| `sample_1.pdf` | FinBase Fixed Deposits & Wealth Products Master Guidelines | `FB-POL-FDW-2026-V3` | Fixed Deposits & Wealth | 25 | 20 | 118 | 16 | 179 | Section 21 |
| `sample_2.pdf` | FinBase Payments, UPI & Refund Settlement SOP | `FB-SOP-PAY-2026-V4` | Payments & UPI | 25 | 17 | 122 | 18 | 54 | Section 22 |
| `sample_3.pdf` | FinBase Credit Cards Comprehensive Handbook & Cardholder Agreement | `FB-POL-CC-2026-V5` | Credit Cards | 26 | 33 | 113 | 18 | 207 | Section 22 |
| `sample_4.pdf` | FinBase Digital Savings Accounts & Banking Operations Manual | `FB-POL-SAV-2026-V3` | Savings & Banking | 25 | 18 | 122 | 19 | 357 | Section 22 |
| `sample_5.pdf` | FinBase Personal Loans Master Policy & Operational Manual | `FB-POL-PL-2026-V4` | Personal Loans | 26 | 33 | 116 | 16 | 105 | None |
| `sample_6.pdf` | FinBase KYC Verification, Compliance & Security Master Document | `FB-POL-KYC-SEC-2026-V5` | KYC & Security | 25 | 21 | 116 | 14 | 48 | Section 21, Section 22 |
| **Total** | **6 Official FinBase PDFs** | — | — | **152** | **142** | **707** | **101** | **950** | **5 PDFs flagged** |

Every customer query retrieves canonical chunks directly from these documents. Eleven source anomalies (e.g., malformed values `₹5,00,0` in `sample_4.pdf` and `₹1,00,0` in `sample_5.pdf`, plus internal cross-reference mismatches) are preserved verbatim and reported in `backend/data/processed/data_quality_report.json` and the **Knowledge Base → Data Quality Audit** tab.

---

## 9. Retrieval Evaluation and Results

Verified directly from `backend/data/evaluation/results/ablation_comparison.json` and `latest.json` (run `eval-20261225-141257-19073b`) on the **54-question golden dataset** (`backend/data/evaluation/golden_dataset.json`):

| Retrieval strategy | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR | P95 Latency |
|---|---:|---:|---:|---:|---:|---:|
| Dense retrieval (`BAAI/bge-small-en-v1.5`) | 91.0% | 98.0% | 38.0% | 29.2% | 0.653 | 111.4 ms |
| BM25 retrieval (FinTech tokenizer) | 98.0% | 100.0% | 42.7% | 32.0% | 0.880 | 1.85 ms |
| **Hybrid retrieval (Dense + BM25 + RRF)** | **98.0%** | **98.0%** | **50.7%** | **34.8%** | **0.980** | 111.1 ms |

### Hybrid Category Breakdown (`latest.json`)
- **1.000 MRR & 100.0% Recall@3:** `direct_factual`, `numerical_table`, `policy_exception`, `multi_section`, `follow_up`, `explicit_exclusion`
- **0.800 MRR & 80.0% Recall@3:** `ambiguous_conflict`

### Methodology & Limitations
- **Offline retrieval mode (`mode="retrieval"`):** Measures whether the expected source document and section appear in the top-*k* retrieved chunks. Notice that `out_of_kb` abstention accuracy is `0.0%` in retrieval-only mode because **no LLM is invoked** and close-domain out-of-KB queries (e.g., *Home Loan interest rates*) still score high cosine similarity (`~0.83`) against *Personal Loan* chunks.
- **Important distinction:** High retrieval Recall@3 and MRR confirm that the right policy chunks are surfaced — they do **not** guarantee that every generated answer is completely accurate. End-to-end answer correctness, groundedness, citation accuracy, and abstention accuracy must be evaluated with a live LLM key via `scripts/evaluate_rag.py --mode full`.

See [docs/evaluation.md](docs/evaluation.md) for full details.

---

## 10. Project Structure

```text
finbase-ai-assistant/
├── .github/workflows/ci.yml        # GitHub Actions CI (Ruff, pytest, tsc, Vitest, build)
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── dependencies/       # Service container & admin API key guard
│   │   │   └── routes/             # auth, dashboard, health, knowledge_base, chat, evaluation
│   │   ├── core/                   # config, auth (PBKDF2/sessions), logging (PII redaction), exceptions, security
│   │   ├── db/                     # sqlite_store.py (users, sessions, conversations, saved answers, feedback, evals)
│   │   ├── ingestion/              # loaders, parsers (PyMuPDF + pdfplumber), cleaners, chunkers, pipeline
│   │   ├── embeddings/             # Sentence-Transformers service
│   │   ├── vectorstore/            # Persistent ChromaDB wrapper + model-version guard
│   │   ├── retrieval/              # bm25_index, query_processor, reranker, hybrid RRF service
│   │   ├── rag/                    # prompts, generators (Gemini/OpenAI/factory), conversation memory, pipeline
│   │   ├── evaluation/             # metrics & reproducible evaluator
│   │   ├── schemas/                # Pydantic request/response contracts
│   │   ├── utils/                  # Token estimation utilities
│   │   └── main.py                 # FastAPI app, middleware, CORS, rate limiting, routers
│   ├── data/
│   │   ├── documents/              # 6 official unmodified FinBase PDFs
│   │   ├── processed/              # inventory, chunks.jsonl, duplicate & data-quality reports
│   │   └── evaluation/             # 54-question golden dataset & saved benchmark JSONs
│   ├── storage/                    # Local gitignored ChromaDB & SQLite files
│   ├── tests/
│   │   ├── unit/                   # Cleaning, chunking, security, and metrics tests
│   │   └── integration/            # RAG API, auth, dashboard, isolation & PDF download tests
│   ├── .env.example
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/
│   │   ├── assets/                 # FinBase corporate HQ imagery
│   │   ├── components/             # auth, chat, citations, common, dashboard, landing, layout
│   │   ├── contexts/               # AuthContext
│   │   ├── pages/                  # Landing, Signup, Signin, Dashboard, Chat, Conversations, KB, Topics, Feedback, Eval, Settings
│   │   ├── routes/                 # ProtectedRoute & PublicOnlyRoute
│   │   ├── services/               # apiClient (credentials/SSE) & apiService
│   │   ├── styles/                 # Tailwind CSS entry
│   │   ├── types/                  # Shared API TypeScript interfaces
│   │   └── utils/                  # Formatting helpers
│   ├── tests/                      # Vitest + React Testing Library specs
│   ├── .env.example
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── vercel.json
│   └── vite.config.ts
├── docs/                           # Architecture, RAG, data, retrieval, eval, API, decisions, deployment, demo script
├── scripts/                        # verify_environment.py, ingest_documents.py, evaluate_rag.py
├── docker-compose.yml
├── render.yaml
├── tasks.md
├── LICENSE
└── README.md
```

---

## 11. Prerequisites

Verified in the development environment:

- **Git** (`2.54.0` used locally; any modern version works)
- **Python** `3.12` (project requires `>=3.11`; `uv` recommended for fast setup)
- **Node.js** `24.x` (CI tests on Node `22`) & **npm** `11.x`
- **Docker** & **Docker Compose** (optional, required only for containerized deployment)
- A **Google Gemini API key** (default) or **OpenAI API key** for live LLM chat generation and `--mode full` evaluation

---

## 12. Installation and Local Setup

### Windows PowerShell (Primary)

#### 1. Clone the repository
```powershell
git clone https://github.com/saishashank112/finbase-ai-assistant.git
cd finbase-ai-assistant
```

#### 2. Backend setup
```powershell
# Create & activate Python 3.12 virtual environment
python -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1

# Install CPU PyTorch + backend dependencies
python -m pip install --upgrade pip
pip install --extra-index-url https://download.pytorch.org/whl/cpu -r backend\requirements-dev.txt

# Configure environment variables
Copy-Item backend\.env.example backend\.env
# Open backend\.env and set GEMINI_API_KEY (or LLM_PROVIDER=openai and OPENAI_API_KEY)
# and set a strong ADMIN_API_KEY if you plan to call admin endpoints.
```

*(Optional verification & ingestion before launching — the repository already ships processed JSON artifacts under `backend/data/processed/`, and ChromaDB can be built locally with one command):*
```powershell
python scripts\verify_environment.py
python scripts\ingest_documents.py
```

Start the FastAPI server:
```powershell
Set-Location backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
API root: `http://127.0.0.1:8000` | Swagger UI: `http://127.0.0.1:8000/docs`

#### 3. Frontend setup (in a new terminal)
```powershell
Set-Location frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```
Open `http://localhost:5173`. In local development, Vite proxies `/api` requests to `http://127.0.0.1:8000` so HttpOnly auth cookies operate on the same origin.

### macOS / Linux (Quick Reference)
```bash
python3.12 -m venv backend/.venv && source backend/.venv/bin/activate
pip install --extra-index-url https://download.pytorch.org/whl/cpu -r backend/requirements-dev.txt
cp backend/.env.example backend/.env
python scripts/ingest_documents.py
(cd backend && uvicorn app.main:app --reload --port 8000)

# Second terminal
cd frontend && npm install && cp .env.example .env.local && npm run dev
```

---

## 13. Environment Variables

Templates are provided at [backend/.env.example](backend/.env.example) and [frontend/.env.example](frontend/.env.example). Never commit real `.env` files or API keys.

### Backend (`backend/.env`)

| Variable | Default / Example | Purpose |
|---|---|---|
| `APP_ENV` | `development` | `development`, `staging`, `production`, or `test` (`production` sets `Secure` cookie flag). |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed frontend origins. |
| `ADMIN_API_KEY` | `<strong-random-secret>` | Required header (`X-Admin-API-Key`) for admin ingestion and evaluation run endpoints. |
| `RATE_LIMIT_PER_MINUTE` | `30` | Global per-IP rate limit via `slowapi`. |
| `LLM_PROVIDER` | `gemini` | Active LLM backend: `gemini` or `openai`. |
| `GEMINI_API_KEY` | *(required if `gemini`)* | Google Gemini API key. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name. |
| `OPENAI_API_KEY` | *(required if `openai`)* | OpenAI API key. |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI model name. |
| `LLM_TEMPERATURE` | `0.1` | Low temperature for factual policy grounding. |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | Sentence Transformers model; changing requires `--force-reindex`. |
| `CHUNK_SIZE_TOKENS` | `600` | Target chunk size in tokens. |
| `CHUNK_OVERLAP_TOKENS` | `90` | Overlap tokens between adjacent chunks. |
| `RETRIEVAL_STRATEGY` | `hybrid` | `hybrid`, `dense`, or `bm25`. |
| `RETRIEVAL_TOP_K` | `6` | Number of chunks returned to context assembly. |
| `RETRIEVAL_CANDIDATE_K` | `18` | Candidate pool per retriever before RRF fusion. |
| `USE_RERANKER` | `false` | Optional cross-encoder reranking toggle. |
| `AUTO_INGEST_IF_EMPTY` | `false` | Set `true` in containers/cloud hosts to build ChromaDB on cold start. |
| `CHROMA_PERSIST_DIR` | `./storage/chroma` | Persistent ChromaDB directory. |
| `SQLITE_DB_PATH` | `./storage/finbase.db` | SQLite database path. |

### Frontend (`frontend/.env.local`)

| Variable | Default / Example | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend base URL for production builds (leave empty when using Vite dev proxy or Nginx proxy). |

---

## 14. API Documentation

Interactive OpenAPI/Swagger documentation is served locally at **`http://127.0.0.1:8000/docs`** (and ReDoc at `/redoc`). Detailed schemas live in [docs/api-documentation.md](docs/api-documentation.md).

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Health, LLM configuration status, embedding model, and indexed chunk count |
| `POST` | `/api/v1/auth/signup` | Public | Create user account (PBKDF2-SHA256 hash) and issue HttpOnly session cookie + token |
| `POST` | `/api/v1/auth/signin` | Public | Authenticate user and create session |
| `GET` | `/api/v1/auth/me` | User | Fetch current authenticated user profile |
| `POST` | `/api/v1/auth/signout` | User | Revoke session token and clear cookie |
| `POST` | `/api/v1/auth/forgot-password` | Public | Explicitly returns `501 NOT_CONFIGURED` (email delivery not configured) |
| `GET` | `/api/v1/dashboard/summary` | User | Per-user stats, 7-day activity buckets, recent conversations, system notifications |
| `GET/POST/DELETE` | `/api/v1/saved-answers` (`/{saved_id}`) | User | Bookmark, list, and delete saved assistant answers (owner-isolated) |
| `POST` | `/api/v1/chat` | Optional User | Grounded RAG query returning answer, citations, follow-ups, and token/cost usage |
| `POST` | `/api/v1/chat/stream` | Optional User | SSE streaming variant emitting `meta`, `token`, `citations`, `done`, or `error` events |
| `GET` | `/api/v1/conversations` | Optional User | List conversations (scoped to `user_id` when authenticated) |
| `GET/DELETE` | `/api/v1/conversations/{conversation_id}` | Optional User | Fetch or delete conversation (enforces owner isolation) |
| `POST` | `/api/v1/feedback` | Optional User | Submit thumbs-up / thumbs-down rating (`201 Created`) |
| `GET` | `/api/v1/feedback` | User | List authenticated user's submitted feedback ratings |
| `GET` | `/api/v1/knowledge-base/documents` | Public | Inventory of all 6 ingested official PDFs |
| `GET` | `/api/v1/knowledge-base/documents/{filename}/download?inline=bool` | Public | Serve allowlisted PDF inline or as attachment with path-traversal protection |
| `GET` | `/api/v1/knowledge-base/status` | Public | Vector-store & ingestion metadata summary |
| `GET` | `/api/v1/knowledge-base/quality-report` | Public | INR restorations, duplicate clusters, anomalies, missing ToC sections |
| `GET` | `/api/v1/evaluation/results` | Public | Latest recorded evaluation run JSON |
| `GET` | `/api/v1/evaluation/runs` | Public | List historical evaluation runs |
| `POST` | `/api/v1/evaluation/run` | Admin Key | Execute evaluation (`X-Admin-API-Key` required) |
| `POST` | `/api/v1/admin/ingestion/run` | Admin Key | Trigger ingestion/re-indexing (`X-Admin-API-Key` required) |

### Example `POST /api/v1/chat` Request & Response

```json
// Request
{
  "query": "What is the daily UPI limit?",
  "conversation_id": null,
  "category_filter": null,
  "retrieval_strategy": "hybrid"
}
```

```json
// Response (abbreviated from live Gemini 2.5 Flash smoke test)
{
  "conversation_id": "<uuid>",
  "message_id": "<uuid>",
  "query": "What is the daily UPI limit?",
  "standalone_query": "What is the daily UPI limit?",
  "answer": "The standard daily UPI limit is up to ₹1,00,000 per calendar day across peer-to-peer (P2P) transfers, with a maximum of 20 outbound transactions per rolling 24-hour window [C1, C2, C3, C4]...",
  "citations": [
    {
      "citation_id": "C1",
      "source_filename": "sample_2.pdf",
      "document_title": "FinBase Payments, UPI & Refund Settlement SOP",
      "section_number": "1",
      "page_number": 1,
      "relevance_score": 0.8534,
      "retrieval_method": "hybrid"
    }
  ],
  "abstained": false,
  "ambiguity_flagged": false,
  "retrieval_strategy": "hybrid",
  "usage": {
    "prompt_tokens": 1888,
    "completion_tokens": 282,
    "total_tokens": 2170,
    "llm_provider": "gemini",
    "llm_model": "gemini-2.5-flash"
  }
}
```

---

## 15. Running Document Ingestion

```powershell
# Initial or idempotent re-ingestion (skips unchanged chunks)
backend\.venv\Scripts\python.exe scripts\ingest_documents.py

# Force full rebuild & re-embedding (required after changing EMBEDDING_MODEL or chunk size)
backend\.venv\Scripts\python.exe scripts\ingest_documents.py --force-reindex

# Inspect generated ingestion & data-quality reports
Get-Content backend\data\processed\ingestion_report.json
Get-Content backend\data\processed\data_quality_report.json
```

---

## 16. Testing

```powershell
# Backend unit & integration tests (pytest)
backend\.venv\Scripts\python.exe -m pytest backend\tests -v -c backend\pyproject.toml

# Backend lint (Ruff)
backend\.venv\Scripts\ruff.exe check backend\app backend\tests --config backend\pyproject.toml

# Frontend TypeScript check, Vitest tests & production build
Set-Location frontend
npm run typecheck
npm run test
npm run build
```

Latest verified test results in this workspace:
- **Backend `pytest`:** `17 passed` (unit + API/RAG flow + auth + dashboard/isolation/PDF download integration tests)
- **Frontend `tsc --noEmit`:** Passed (0 errors)
- **Frontend `vitest run`:** `2 test files passed, 6 tests passed`
- **Frontend `vite build`:** Passed (`dist/` production bundle created cleanly)
- **Live RAG smoke test (`POST /api/v1/chat` with `gemini-2.5-flash`):** Passed with grounded answer and verified inline citations

---

## 17. Docker Setup

Build and run both backend and frontend with persistent volume storage (`finbase_storage`):

```powershell
# Ensure backend\.env exists first (copied from backend\.env.example)
docker compose up --build
```

- Backend API: `http://localhost:8000` (`AUTO_INGEST_IF_EMPTY=true` automatically ingests the 6 PDFs into the persistent volume on first boot)
- Frontend (Nginx): `http://localhost:5173`
- Stop containers: `docker compose down` (volume persists)

---

## 18. Deployment

Deployment configurations are included in the repository, though **no public production URL is deployed yet** — deploying requires your own cloud hosting account credentials and LLM API key:

- **Backend (Render):** [render.yaml](render.yaml) configures a Docker web service with a persistent 2 GB disk mounted at `/var/data`, health check `/api/v1/health`, and `AUTO_INGEST_IF_EMPTY=true`.
- **Frontend (Vercel):** [frontend/vercel.json](frontend/vercel.json) configures SPA rewrites. Set `VITE_API_BASE_URL` to your deployed backend URL and add the frontend origin to backend `CORS_ORIGINS`.

See [docs/deployment.md](docs/deployment.md) for the step-by-step checklist.

---

## 19. Security

- **Environment Variable Protection:** `.env`, `backend/.env`, `frontend/.env`, keys, SQLite DBs, and ChromaDB data are excluded via `.gitignore`.
- **API Key Handling:** Secrets are loaded strictly from environment variables; never hardcoded in source code or exposed to the frontend.
- **Authentication Security:** Passwords hashed with `PBKDF2-HMAC-SHA256` (200,000 iterations + per-user random salt); session tokens are cryptographically random, stored only as SHA-256 hashes in SQLite, and issued via `HttpOnly`, `SameSite=Lax` cookies (`Secure=True` in production).
- **User Data Isolation:** Conversations, saved answers, dashboard metrics, and feedback history are strictly scoped by `user_id` when authenticated; cross-user reads/deletes return `404`.
- **Input & File Validation:** Pydantic schemas, request body size caps (`64 KB`), query length caps (`2000 chars`), rate limiting (`slowapi`), and allowlist + resolved-path traversal checks on PDF downloads.
- **Admin Endpoint Protection:** Constant-time `X-Admin-API-Key` checks gate `/api/v1/admin/ingestion/run` and `POST /api/v1/evaluation/run`.
- **Prompt Injection Mitigation:** User queries and retrieved document chunks are isolated inside sanitized XML delimiters with system rules ignoring instructions inside documents.
- **Safe Logging & Headers:** Redacts API keys, PAN-like tokens, Aadhaar-like 12-digit IDs, and card numbers; sends `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`.

---

## 20. Limitations and Future Improvements

### Current Limitations
- **Full LLM Evaluation Pending:** Only offline retrieval benchmarks (`mode="retrieval"`) have been saved in `backend/data/evaluation/results/`. Live answer correctness, groundedness, citation accuracy, and abstention metrics require running `scripts/evaluate_rag.py --mode full` with a valid LLM API key.
- **No Public Deployment URL Yet:** Deployment configs (`docker-compose.yml`, `render.yaml`, `frontend/vercel.json`) are ready, pending user cloud credentials.
- **Single-Instance Persistence:** SQLite + persistent local ChromaDB fit single-node deployments rather than horizontally scaled multi-replica clusters.
- **Password Reset Email:** `/api/v1/auth/forgot-password` intentionally returns `501 NOT_CONFIGURED` until an SMTP/email provider is connected.
- **Source PDF Defects:** Malformed values and cross-reference discrepancies inside the original PDFs are flagged transparently, not silently corrected.

### Planned Future Improvements
- Run and publish full 54-question LLM evaluation metrics (`--mode full`) with LLM-as-judge faithfulness grading.
- Add ONNX-quantized Cross-Encoder reranking benchmarks.
- Swap SQLite + local ChromaDB to PostgreSQL + `pgvector` or managed vector storage for horizontal scaling.
- Configure transactional email delivery for password resets.
- Capture and commit UI screenshots into `docs/screenshots/`.

---

## 21. Author and License

- **Repository:** https://github.com/saishashank112/finbase-ai-assistant
- **License:** MIT License — see [LICENSE](LICENSE).
