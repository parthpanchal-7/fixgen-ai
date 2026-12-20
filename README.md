# FixGen AI

**Contextualized Field Repair Intelligence for Multi-Generational Machinery**  
Built by **Team Synthron** — Track: Industry 4.0 & Manufacturing (IND02).

FixGen AI is a generation-aware industrial repair assistant combining **Gemini Vision + OCR**, optional **CLIP visual similarity**, and **Dual-Query RAG** (ChromaDB + SQLite) to:
1. Identify machinery type and generation from a photo or nameplate (Pillar Drills, Mill-Drills, Drill Presses).
2. Retrieve grounded, page-cited troubleshooting instructions from the exact generation manual.
3. Run a simultaneous **cross-generation query** to flag conflicting specifications and safety warnings.
4. Detect **local or unlisted manufacturers** and route them through a guided intake flow (company name, model/year, motor rating plate, purchase bill, or manual) with a 3-tier trust badge.

---

## Project Structure

```text
FixGen-AI/
├── frontend/          # React + Vite UI (deploy on Vercel)
├── backend/           # FastAPI + Gemini + ChromaDB + SQLite (deploy on HF Spaces / Render)
├── scripts/           # Offline dataset download, PDF ingestion & CLIP indexing
├── dataset/           # Created automatically when running scripts/build_dataset.py (gitignored)
├── docs/              # Architecture notes & presentation assets
└── docker-compose.yml # Local full-stack runner
```

See `docs/architecture.md` for full system design, gating thresholds, and API contracts.

---

## Quick Start (Local Development)

### 1. Configure Environment Variables
```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```
Add your Google AI Studio key to `backend/.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### 2. Run Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

### 3. Run Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:5173`

---

## Build & Index the Dataset (Run Locally Once)

Pre-index `backend/storage/chroma_db/` and `backend/storage/fixgen.db` locally before deploying to a free-tier host:

```bash
pip install -r scripts/requirements-scripts.txt

# 1. Download reference images (~30+ OEMs) & direct PDF manuals
python scripts/build_dataset.py

# 2. (Recommended) Skim dataset/images/ and remove off-topic thumbnails

# 3. Parse & index PDF manuals into ChromaDB + SQLite
python scripts/ingest_manuals.py

# 4. (Optional) Compute CLIP visual embeddings for reference images
python scripts/index_clip_images.py
```

---

## Free-Tier Deployment

- **Frontend (Vercel):** Set Root Directory to `frontend` and add `VITE_API_BASE_URL` pointing to your deployed backend.
- **Backend (Hugging Face Spaces — Docker):** Point to `backend/Dockerfile` (exposes port `7860`). Add `GEMINI_API_KEY` as a Space secret.
  - Set `ENABLE_CLIP=false` in `backend/.env` if deploying on a strict 512 MB RAM tier (e.g., Render Free) to rely purely on Gemini Vision + OCR + ChromaDB.
