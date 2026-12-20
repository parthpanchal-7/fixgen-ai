import asyncio
from pathlib import Path
import uuid
from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from app.config import settings
from app.db.sqlite import get_manual_by_hash, insert_manual, list_manuals
from app.services.cache_service import manuals_cache
from app.services.pdf_service import compute_pdf_hash, index_oem_manual

router = APIRouter(prefix="/api", tags=["manuals"])


@router.get("/manuals")
def get_manuals(response: Response):
    response.headers["Cache-Control"] = "public, max-age=30, stale-while-revalidate=60"
    cached = manuals_cache.get("all")
    if cached is not None:
        return {"manuals": cached}
    manuals = list_manuals()
    manuals_cache.set("all", manuals)
    return {"manuals": manuals}


@router.post("/manuals/upload")
async def upload_manual(
    file: UploadFile = File(...),
    brand: str = Form(...),
    model: str = Form(""),
    machine_type: str = Form(...),
    generation: str = Form(...),
):
    filename = Path(file.filename or "manual.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    pdf_bytes = await file.read()
    if len(pdf_bytes) > settings.max_pdf_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"PDF '{filename}' exceeds the {settings.max_pdf_bytes // (1024 * 1024)} MB limit.",
        )

    file_hash = compute_pdf_hash(pdf_bytes)
    existing = get_manual_by_hash(file_hash)
    if existing:
        return {
            "id": existing["id"],
            "filename": existing["filename"],
            "chunk_count": existing["chunk_count"],
            "status": "already_indexed",
        }

    settings.manuals_dir.mkdir(parents=True, exist_ok=True)
    save_path = settings.manuals_dir / filename
    save_path.write_bytes(pdf_bytes)

    chunk_count = await asyncio.to_thread(
        index_oem_manual,
        pdf_bytes=pdf_bytes,
        filename=filename,
        brand=brand,
        model=model,
        machine_type=machine_type,
        generation=generation,
    )

    manual_id = str(uuid.uuid4())
    insert_manual(
        manual_id,
        brand,
        model,
        machine_type,
        generation,
        filename,
        chunk_count,
        file_hash=file_hash,
    )
    manuals_cache.clear()

    return {
        "id": manual_id,
        "filename": filename,
        "chunk_count": chunk_count,
        "status": "indexed",
    }
