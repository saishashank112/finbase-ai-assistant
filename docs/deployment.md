# Deployment Guide

## Option 1: Local Docker Compose (Recommended Full-Stack Check)
```bash
cp backend/.env.example backend/.env
# Add GEMINI_API_KEY (or OPENAI_API_KEY) and a strong ADMIN_API_KEY
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API / Swagger: `http://localhost:8000/docs`
- Persistent volume `finbase_storage` retains ChromaDB vectors and SQLite DB across restarts.

## Option 2: Render (Backend) + Vercel (Frontend)

### Backend on Render
1. Push repository to GitHub.
2. Create a new **Blueprint** or **Web Service** using `render.yaml` (`rootDir: backend`, Docker runtime).
3. Configure secrets in Render Dashboard:
   - `LLM_PROVIDER=gemini` (or `openai`)
   - `GEMINI_API_KEY` (or `OPENAI_API_KEY`)
   - `ADMIN_API_KEY` (auto-generated or strong random token)
   - `CORS_ORIGINS=https://<your-vercel-domain>.vercel.app`
4. Mount the 2 GB persistent disk at `/var/data` (configured in `render.yaml`). On first boot, `AUTO_INGEST_IF_EMPTY=true` automatically ingests the 6 PDFs into `/var/data/chroma`.
5. Verify `GET https://<render-url>/api/v1/health` returns `"vector_store_ready": true`.

### Frontend on Vercel
1. Import repository in Vercel with **Root Directory** = `frontend`.
2. Framework preset: **Vite** (`npm run build`, output `dist`).
3. Add environment variable:
   - `VITE_API_BASE_URL=https://<render-url>`
4. `frontend/vercel.json` handles SPA route rewrites (`/knowledge-base`, `/evaluation`, `/settings`).
5. Update `CORS_ORIGINS` on Render to include the live Vercel URL and test end-to-end.

> **Important Free-Tier Note:** Loading PyTorch + Sentence-Transformers requires ~600 MB–1 GB RAM. Render's `standard` plan (or any 1 GB+ container host such as Railway/Fly.io/Cloud Run) is recommended over 512 MB free instances.
