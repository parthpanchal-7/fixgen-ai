import asyncio
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.config import settings
from app.db.sqlite import list_pending_unlisted, save_unlisted_machine
from app.services.pdf_service import index_session_manual
from app.services.rag_service import (
    query_dual_generation_async,
    query_session_manual,
    synthesize_answer,
)
from app.services.storage_service import load_session_meta, load_temp_file, save_temp_file
from app.services.vision_service import fuse_local_machine_evidence

router = APIRouter(prefix="/api", tags=["local-machines"])


def _enforce_upload_limit(name: str, blob: bytes, is_pdf: bool) -> None:
    limit = settings.max_pdf_bytes if is_pdf else settings.max_image_bytes
    if len(blob) > limit:
        kind = "PDF" if is_pdf else "Image"
        raise HTTPException(
            status_code=413,
            detail=f"{kind} '{name}' exceeds the {limit // (1024 * 1024)} MB limit.",
        )


@router.post("/submit-local-machine")
async def submit_local_machine(
    session_id: str = Form(...),
    question: str = Form(...),
    company_name: Optional[str] = Form("Unbranded / Local"),
    model_number: Optional[str] = Form(None),
    purchase_year: Optional[int] = Form(None),
    extra_photos: Optional[List[UploadFile]] = File(None),
    bill_file: Optional[UploadFile] = File(None),
    manual_file: Optional[UploadFile] = File(None),
):
    total_files = len(extra_photos or []) + (1 if bill_file else 0) + (1 if manual_file else 0)
    if total_files > settings.max_files_per_request:
        raise HTTPException(
            status_code=413,
            detail=f"Too many files. Maximum {settings.max_files_per_request} files per request.",
        )

    evidence: list[tuple[bytes, str]] = []
    initial = load_temp_file(session_id, "initial.jpg")
    if initial:
        evidence.append((initial, "image/jpeg"))

    if extra_photos:
        for idx, photo in enumerate(extra_photos):
            photo_name = Path(photo.filename or f"extra_{idx}.jpg").name
            blob = await photo.read()
            _enforce_upload_limit(photo_name, blob, is_pdf=False)
            save_temp_file(session_id, f"extra_{idx}.jpg", blob)
            evidence.append((blob, photo.content_type or "image/jpeg"))

    if bill_file:
        bill_name = Path(bill_file.filename or "bill.jpg").name
        bill_bytes = await bill_file.read()
        _enforce_upload_limit(
            bill_name,
            bill_bytes,
            is_pdf=bill_name.lower().endswith(".pdf") or bill_file.content_type == "application/pdf",
        )
        save_temp_file(session_id, f"bill_{bill_name}", bill_bytes)
        evidence.append((bill_bytes, bill_file.content_type or "image/jpeg"))

    fused = await asyncio.to_thread(
        fuse_local_machine_evidence,
        evidence_items=evidence,
        company_name=company_name or "Unbranded / Local",
        model_number=model_number,
        purchase_year=purchase_year,
    )

    meta = load_session_meta(session_id)
    machine_type = fused.get("machine_type") or meta.get("vision", {}).get("machine_type") or "pillar_drill"
    if machine_type == "unknown":
        machine_type = "pillar_drill"
    inferred_gen = fused.get("inferred_generation") or "gen1"

    collection_name = None
    other_chunks = []
    extra_media: list[tuple[bytes, str]] = []

    if manual_file:
        manual_name = Path(manual_file.filename or "manual").name
        manual_bytes = await manual_file.read()
        is_pdf_manual = manual_name.lower().endswith(".pdf") or manual_file.content_type == "application/pdf"
        _enforce_upload_limit(manual_name, manual_bytes, is_pdf=is_pdf_manual)
        save_temp_file(session_id, f"manual_{manual_name}", manual_bytes)
        if is_pdf_manual:
            collection_name = f"session_{session_id.replace('-', '_')}"
            await asyncio.to_thread(index_session_manual, manual_bytes, manual_name, collection_name)
            target_chunks = await asyncio.to_thread(query_session_manual, collection_name, question, 5)
        else:
            # Photographed manual page or wiring diagram — pass directly to Gemini Vision
            extra_media.append((manual_bytes, manual_file.content_type or "image/jpeg"))
            target_chunks = []
        trust_tier = "user_uploaded_manual"
        disclaimer = f"Troubleshooting based on your uploaded manual for {fused.get('confirmed_company')}."
    else:
        target_chunks, other_chunks, _ = await query_dual_generation_async(
            machine_type, inferred_gen, question, top_k=5
        )
        trust_tier = "generic_architecture_fallback"
        disclaimer = (
            f"Exact manual for {fused.get('confirmed_company')} is not in our database. "
            f"Showing safe troubleshooting matched to {inferred_gen} {machine_type.replace('_', ' ')} architecture. "
            "Verify voltage, wiring, and fuse ratings directly against your motor nameplate."
        )

    result = await asyncio.to_thread(
        synthesize_answer,
        question=question,
        machine_profile=fused,
        target_chunks=target_chunks,
        other_gen_chunks=other_chunks,
        trust_tier=trust_tier,
        extra_media=extra_media or None,
    )

    save_unlisted_machine(
        session_id=session_id,
        profile=fused,
        detected_machine_type=machine_type,
        has_manual=bool(manual_file),
        has_bill=bool(bill_file),
        session_collection=collection_name,
    )

    return {
        "status": "resolved_local_machine",
        "session_id": session_id,
        "trust_tier": trust_tier,
        "disclaimer": disclaimer,
        "machine_profile": fused,
        "saved_for_review": True,
        **result,
    }


@router.get("/local/pending")
def get_pending_local_machines():
    return {"submissions": list_pending_unlisted()}
