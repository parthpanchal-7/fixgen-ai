# FixGen AI — System Architecture

## 1. Core Pipeline (2-Stage Hybrid VLM + Dual-Query RAG)

Instead of training a custom VLM from scratch, FixGen AI uses a fast, grounded 2-stage pipeline:

1. **Stage A — Visual Identification & OCR (`vision_service.py`)**
   - Client resizes uploaded photo to max `1024px` JPEG (`frontend/src/utils/imageResize.js`).
   - Gemini Vision returns strict JSON: `machine_type`, `detected_brand`, `brand_status`, `detected_model`, `nameplate_ocr_text`, `visual_generation_guess`, `visual_clues`, `closest_architecture_family`, `confidence`, and `missing_evidence`.
   - Optional `clip_service.py` compares the image against `clip_refs` in ChromaDB using `clip-ViT-B-32`.

2. **Stage B — Gating & Dual-Query RAG (`rag_service.py`)**
   - **Gate 1 (Unknown / Local Manufacturer):** Triggered when `brand_status` is `unknown_or_local` or `unreadable`, or the brand is not in `KNOWN_OEMS`. Returns `status: "unknown_manufacturer"` with a `session_id` and requested fields/uploads.
   - **Gate 2 (Confidence Gate):** Triggered when a known brand is detected with `confidence < CONFIDENCE_THRESHOLD` (default `85`) and no readable model code. Returns `status: "needs_clarification"` with 1-tap disambiguating options.
   - **Gate 3 (Verified Dual-Query RAG):**
     - Query A: Top chunks filtered to `machine_type == X` AND `generation == Y`.
     - Query B: Top chunks filtered to `machine_type == X` AND `generation != Y` (cross-generation conflict detection).
     - Gemini synthesizes a grounded answer with page-level citations and explicit cross-generation safety alerts.

---

## 2. Local / Unlisted Manufacturer Intake Flow

When a machine comes from a regional or unbranded workshop:
1. User enters optional `company_name`, `model_number`, and `purchase_year`, and uploads optional extra photos (nameplate, motor rating plate, control panel), a purchase bill/invoice, or a user manual.
2. `POST /api/submit-local-machine` fuses all images + bill via Gemini multimodal JSON extraction to recover motor specs (`voltage`, `phase`, `kw_hp`, `rpm`, `amps`) and functional generation (`gen1` / `gen2` / `gen3`).
3. **3-Tier Trust Badges:**
   - `verified_oem_manual` (Green): Exact OEM manual in ChromaDB.
   - `user_uploaded_manual` (Blue): Technician's uploaded PDF indexed into temporary `session_<id>` collection.
   - `generic_architecture_fallback` (Amber): Generation-matched safe guidance from equivalent reference manuals with a prominent motor-plate verification warning.
4. Metadata is stored in SQLite (`unlisted_machines`) with `review_status = "pending_review"` so the knowledge base grows over time.

---

## 3. Generation Classification Heuristics

| Machine Type | Gen 1 (Manual / Belt) | Gen 2 (Geared / DRO / Variable) | Gen 3 (Digital / Smart / CNC) |
| :--- | :--- | :--- | :--- |
| **Pillar Drill** | Hinged belt-pulley hood, toggle/paddle switch | Geared headstock with shift levers | OLED/LED panel, stepless rotary dial, digital depth |
| **Mill-Drill** | Smooth round cylindrical column, belt drive | Square dovetail column, geared head or DRO | Enclosed CNC frame without manual handwheels |
| **Drill Press** | Stepped-pulley cover, basic safety key switch | Integrated LCD RPM/depth display, variable dial | Direct-drive DVR programmable electronic head |

---

## 4. API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service status, DB stats, and CLIP availability |
| `POST` | `/api/identify-and-diagnose` | Upload initial image + question; returns diagnosis or gate response |
| `POST` | `/api/clarify` | Resolve a low-confidence gate with the user's chosen generation |
| `POST` | `/api/submit-local-machine` | Submit unlisted OEM details, motor plate, bill, and/or manual |
| `GET` | `/api/local/pending` | List pending unlisted machine submissions |
| `GET` | `/api/manuals` | List all indexed manuals in SQLite |
| `POST` | `/api/manuals/upload` | Upload and index a new OEM PDF manual |
