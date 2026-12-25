# Retrieval Strategy

Implemented in `backend/app/retrieval/`:

1. **Canonical Deduplicated Corpus:** Indexes canonical representatives only (`is_canonical=True`), eliminating the ~85–90% duplicate boilerplate/FAQ flooding problem.
2. **Dense Vector Search (`ChromaDB`):** Cosine similarity over normalized `BAAI/bge-small-en-v1.5` (384-d) embeddings with BGE asymmetric query prefixing (`Represent this sentence for searching relevant passages: `).
3. **Lexical Search (`BM25Okapi`):** Custom FinTech tokenizer preserving response codes (`U69`, `U88`), tax forms (`15G`, `15H`), security acronyms (`2FA`, `MAD`, `FOIR`, `DTI`), loan codes (`PL-MICRO`, `PL-CORE`), percentages (`3.49%`), and settlement timelines (`T+2`, `T+5`).
4. **Reciprocal Rank Fusion (RRF):** Merges dense and BM25 rankings using `1 / (rrf_k + rank)` (`rrf_k = 60`), multiplied by mild `content_role` priority weights (`fee_schedule`: 1.10, `core_policy`: 1.08, `faq_canonical`: 1.00, `ops_standard_canonical`: 0.94, `ext_annexure`: 0.85).
5. **Optional Cross-Encoder Reranking:** `cross-encoder/ms-marco-MiniLM-L-6-v2` behind `USE_RERANKER=true` for ablation testing.
6. **Abstention Gate:** When all candidate chunks fall below `MIN_RELEVANCE_SCORE` (and fail strong BM25 match ≥ `0.72`), returns empty results so the pipeline abstains safely instead of asking the LLM to extrapolate.
