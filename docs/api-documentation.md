# API Documentation

Interactive OpenAPI/Swagger UI is served automatically at `/docs` and ReDoc at `/redoc` when the backend is running.

## Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Liveness, vector store chunk count, LLM config status & warnings |
| `GET` | `/api/v1/knowledge-base/documents` | Public | Inventory of ingested PDFs with metadata, chunk counts, duplicates & missing ToC gaps |
| `GET` | `/api/v1/knowledge-base/status` | Public | Embedding model metadata, chunk params, duplicate & anomaly totals |
| `GET` | `/api/v1/knowledge-base/quality-report` | Public | Currency normalization counts, duplicate summary & flagged anomalies |
| `POST` | `/api/v1/chat` | Rate-limited | Grounded RAG query returning verified citations, abstention flag & telemetry |
| `POST` | `/api/v1/chat/stream` | Rate-limited | SSE streaming response (`meta`, `token`, `citations`, `done`, `error`) |
| `GET` | `/api/v1/conversations` | Public | List recent conversation summaries |
| `GET` | `/api/v1/conversations/{id}` | Public | Full message history including citations & feedback |
| `DELETE` | `/api/v1/conversations/{id}` | Public | Delete conversation and cascade messages |
| `POST` | `/api/v1/feedback` | Rate-limited | Persist thumbs-up/down rating for an assistant message |
| `GET` | `/api/v1/evaluation/results` | Public | Latest saved real evaluation run |
| `GET` | `/api/v1/evaluation/runs` | Public | History of saved evaluation runs |
| `POST` | `/api/v1/evaluation/run` | `X-Admin-API-Key` | Execute evaluation run (`retrieval` or `full`) |
| `POST` | `/api/v1/admin/ingestion/run` | `X-Admin-API-Key` | Trigger idempotent re-ingestion / optional `?force_reindex=true` |

## Safe Error Envelope
All error responses follow:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Safe client-facing message without stack traces."
  }
}
```
