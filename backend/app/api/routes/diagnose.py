import asyncio
import hashlib
import json
import uuid
from pathlib import Path
from typing import Any, List, Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from app.config import settings
from app.constants import GENERATION_OPTIONS, KNOWN_OEMS_LOWER
from app.models.schemas import ClarifyRequest
from app.services.cache_service import clarify_cache
from app.services.clip_service import query_similar_images
from app.services.pdf_service import index_session_manual, inspect_pdf_for_notebook
from app.services.rag_service import (
    query_dual_generation_async,
    query_session_manual,
    synthesize_answer,
)
from app.services.storage_service import (
    load_session_meta,
    load_temp_file,
    save_session_meta,
    save_temp_file,
)
from app.services.vision_service import identify_from_sources

router = APIRouter(prefix="/api", tags=["diagnose"])

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VISUAL_CUE_WORDS = (
    "look",
    "see",
    "image",
    "photo",
    "picture",
    "shown",
    "visible",
    "plate",
    "label",
    "color",
    "wire",
    "wiring",
    "diagram",
    "rust",
    "crack",
    "leak",
    "broken",
    "damage",
    "button",
    "switch",
    "panel",
    "screen",
    "read",
)


def _session_collection_name(session_id: str) -> str:
    clean_id = (session_id or "").strip()
    return f"session_{clean_id.replace('-', '_')}"


def _parse_json_param(raw: Optional[str], default: Any) -> Any:
    if raw is None or not raw.strip():
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def _has_visual_cue(question: str) -> bool:
    q = (question or "").lower()
    return any(cue in q for cue in VISUAL_CUE_WORDS)


def _trim_history(history: list[dict[str, str]]) -> list[dict[str, str]]:
    trimmed = []
    for turn in (history or [])[-6:]:
        text = (turn.get("text") or "").strip()[:600]
        if text:
            trimmed.append({"role": turn.get("role") or "user", "text": text})
    return trimmed


def _clarify_cache_key(
    prior_session_id: Optional[str],
    req: ClarifyRequest,
) -> str:
    payload = [
        prior_session_id,
        req.machine_type,
        (req.brand or "").strip().lower(),
        (req.model or "").strip().lower(),
        req.selected_generation,
        bool(req.use_oem_library),
        sorted(req.active_sources) if req.active_sources is not None else None,
        " ".join(req.question.strip().lower().split()),
    ]
    return hashlib.sha256(json.dumps(payload).encode("utf-8")).hexdigest()


def _resolve_trust_and_disclaimer(
    target_chunks: list[dict],
    used_fallback: bool,
    machine_type: str,
    generation: str,
    brand: str | None = None,
) -> tuple[str, str | None]:
    if not target_chunks:
        return (
            "generic_architecture_fallback",
            f"No indexed manual was found for this exact model/generation ({generation} {machine_type.replace('_', ' ')}). "
            "Showing general safety-first guidance; verify electrical ratings directly on the motor nameplate.",
        )
    if used_fallback:
        brand_label = f" for {brand}" if brand else ""
        return (
            "verified_oem_manual",
            f"Exact manual chunks{brand_label} ({generation}) were unavailable or limited; "
            f"a same-generation equivalent {machine_type.replace('_', ' ')} manual was used.",
        )
    return "verified_oem_manual", None


async def _retrieve_and_resolve(
    session_id: Optional[str],
    machine_type: str,
    generation: str,
    question: str,
    brand: str | None,
    use_oem_library: bool,
    active_sources: Optional[list[str]],
) -> tuple[list[dict], list[dict], str, str | None]:
    clean_session = (session_id or "").strip() or None

    async def _fetch_session() -> list[dict]:
        if not clean_session:
            return []
        return await asyncio.to_thread(
            query_session_manual,
            _session_collection_name(clean_session),
            question,
            5,
            active_sources,
        )

    async def _fetch_oem() -> tuple[list[dict], list[dict], bool]:
        if use_oem_library and machine_type and machine_type != "unknown" and generation in ("gen1", "gen2", "gen3"):
            return await query_dual_generation_async(
                machine_type, generation, question, brand=brand
            )
        return [], [], False

    session_chunks, (oem_chunks, other_chunks, used_fallback) = await asyncio.gather(
        _fetch_session(),
        _fetch_oem(),
    )

    target_chunks = session_chunks + oem_chunks

    if session_chunks and not oem_chunks:
        return target_chunks, other_chunks, "user_uploaded_manual", None

    if session_chunks and oem_chunks:
        if used_fallback:
            brand_label = f" for {brand}" if brand else ""
            return (
                target_chunks,
                other_chunks,
                "user_uploaded_manual",
                f"Exact OEM manual chunks{brand_label} ({generation}) were unavailable or limited; "
                f"combining your uploaded manual with a same-generation equivalent {machine_type.replace('_', ' ')} manual.",
            )
        return target_chunks, other_chunks, "verified_oem_manual", None

    trust_tier, disclaimer = _resolve_trust_and_disclaimer(
        target_chunks, used_fallback, machine_type, generation, brand=brand
    )
    return target_chunks, other_chunks, trust_tier, disclaimer


def _collect_session_media(
    session_id: Optional[str],
    sources: list[dict[str, Any]],
    active_sources: Optional[list[str]],
    limit: int = 3,
) -> list[tuple[bytes, str]]:
    clean_session = (session_id or "").strip() or None
    if not clean_session:
        return []
    media: list[tuple[bytes, str]] = []
    for src in sources:
        name = src.get("name")
        if not name:
            continue
        if active_sources is not None and name not in active_sources:
            continue
        mime = src.get("mime") or ""
        if mime.startswith("image/"):
            blob = load_temp_file(clean_session, name)
            if blob:
                media.append((blob, mime))
        elif src.get("scan_file"):
            blob = load_temp_file(clean_session, src["scan_file"])
            if blob:
                media.append((blob, "image/png"))
        if len(media) >= limit:
            break
    return media


@router.post("/identify-and-diagnose")
async def identify_and_diagnose(
    files: List[UploadFile] = File(default=[]),
    question: str = Form("Identify this machine and summarize key specs and troubleshooting info."),
    session_id: Optional[str] = Form(None),
    use_oem_library: bool = Form(True),
    active_sources: Optional[str] = Form(None),
    file_roles: Optional[str] = Form(None),
):
    session_id = (session_id or "").strip() or str(uuid.uuid4())
    meta = load_session_meta(session_id)
    existing_sources: list[dict[str, Any]] = meta.get("sources") or []
    sources_by_name: dict[str, dict[str, Any]] = {
        s["name"]: dict(s) for s in existing_sources if s.get("name")
    }
    text_by_name: dict[str, str] = dict(meta.get("text_snippets") or {})

    roles_map: dict[str, str] = _parse_json_param(file_roles, {})
    active_list: Optional[list[str]] = _parse_json_param(active_sources, None)

    incoming: list[UploadFile] = list(files or [])

    if len(incoming) > settings.max_files_per_request:
        raise HTTPException(
            status_code=413,
            detail=f"Too many files. Maximum {settings.max_files_per_request} files per request.",
        )

    if not incoming and not sources_by_name:
        raise HTTPException(status_code=400, detail="Upload at least one image or PDF source.")

    collection_name = _session_collection_name(session_id)
    first_photo_bytes: bytes | None = None

    for upload in incoming:
        filename = Path(upload.filename or "upload").name
        blob = await upload.read()
        if not blob:
            continue
        mime = upload.content_type or "application/octet-stream"
        ext = Path(filename).suffix.lower()
        req_role = roles_map.get(filename)

        if mime.startswith("image/") or ext in IMAGE_EXTS:
            if len(blob) > settings.max_image_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"Image '{filename}' exceeds the {settings.max_image_bytes // (1024 * 1024)} MB limit.",
                )
            img_mime = mime if mime.startswith("image/") else "image/jpeg"
            save_temp_file(session_id, filename, blob)
            if first_photo_bytes is None:
                first_photo_bytes = blob
                save_temp_file(session_id, "initial.jpg", blob)
            sources_by_name[filename] = {
                "name": filename,
                "role": req_role or "photo",
                "chunks": 0,
                "mime": img_mime,
            }
        elif ext == ".pdf" or mime == "application/pdf":
            if len(blob) > settings.max_pdf_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"PDF '{filename}' exceeds the {settings.max_pdf_bytes // (1024 * 1024)} MB limit.",
                )
            save_temp_file(session_id, filename, blob)
            info = await asyncio.to_thread(inspect_pdf_for_notebook, blob)
            if req_role == "manual" or (info["page_count"] > 2 and req_role != "bill"):
                role = "manual"
                chunks = await asyncio.to_thread(index_session_manual, blob, filename, collection_name)
            else:
                role = req_role or "bill"
                chunks = 0

            if info.get("preview_text"):
                text_by_name[filename] = f"[{filename} ({role})]\n{info['preview_text']}"

            scan_file = None
            if info.get("scanned_page_png"):
                scan_file = f"__scan_{filename}.png"
                save_temp_file(session_id, scan_file, info["scanned_page_png"])

            sources_by_name[filename] = {
                "name": filename,
                "role": role,
                "chunks": chunks,
                "mime": "application/pdf",
                **({"scan_file": scan_file} if scan_file else {}),
            }

    sources = list(sources_by_name.values())
    has_session_manual = any(s.get("role") == "manual" for s in sources)

    vision_media = _collect_session_media(session_id, sources, active_sources=None, limit=4)
    text_snippets = list(text_by_name.values())

    if first_photo_bytes is None:
        for src in sources:
            if (src.get("mime") or "").startswith("image/"):
                first_photo_bytes = load_temp_file(session_id, src["name"])
                if first_photo_bytes:
                    break

    if first_photo_bytes:
        vision, clip_matches = await asyncio.gather(
            asyncio.to_thread(identify_from_sources, vision_media, text_snippets),
            asyncio.to_thread(query_similar_images, first_photo_bytes, 3),
        )
    else:
        vision = await asyncio.to_thread(identify_from_sources, vision_media, text_snippets)
        clip_matches = []

    vision["clip_matches"] = clip_matches

    save_session_meta(
        session_id,
        {
            "vision": vision,
            "question": question,
            "sources": sources,
            "text_snippets": text_by_name,
        },
    )

    raw_brand = (vision.get("detected_brand") or "").strip()
    is_known_brand = raw_brand.lower() in KNOWN_OEMS_LOWER
    brand_status = vision.get("brand_status", "unknown_or_local")
    confidence = int(vision.get("confidence") or 0)
    top_clip_sim = clip_matches[0]["similarity"] if clip_matches else 1.0

    # Gate 1 & 2 only apply when the user has not provided their own manual
    if not has_session_manual:
        if (
            brand_status in ("unknown_or_local", "unreadable")
            or not is_known_brand
            or (top_clip_sim < settings.clip_threshold and not vision.get("detected_model"))
        ):
            return {
                "status": "unknown_manufacturer",
                "session_id": session_id,
                "sources": sources,
                "identification": vision,
                "preliminary_detection": {
                    "machine_type": vision.get("machine_type"),
                    "detected_brand": raw_brand or None,
                    "visual_generation_guess": vision.get("visual_generation_guess"),
                    "closest_architecture": vision.get("closest_architecture_family"),
                    "confidence": confidence,
                },
                "message": (
                    "This machine appears to be from a local or unlisted manufacturer "
                    "(or its badge isn't clearly visible). Share a few extra details so "
                    "I can lock the right generation and give safe troubleshooting steps."
                ),
                "can_skip_for_generic": True,
            }

        machine_type = vision.get("machine_type", "pillar_drill")
        gen_guess = vision.get("visual_generation_guess", "uncertain")
        if (confidence < settings.confidence_threshold or gen_guess == "uncertain") and not vision.get("detected_model"):
            return {
                "status": "needs_clarification",
                "session_id": session_id,
                "sources": sources,
                "identification": vision,
                "detected": machine_type,
                "confidence": confidence,
                "question": "Which hardware layout matches your unit best?",
                "options": GENERATION_OPTIONS.get(machine_type, GENERATION_OPTIONS["pillar_drill"]),
            }

    machine_type = vision.get("machine_type", "pillar_drill")
    gen_guess = vision.get("visual_generation_guess", "uncertain")
    target_gen = gen_guess if gen_guess in ("gen1", "gen2", "gen3") else "gen1"

    target_chunks, other_chunks, trust_tier, disclaimer = await _retrieve_and_resolve(
        session_id=session_id,
        machine_type=machine_type,
        generation=target_gen,
        question=question,
        brand=raw_brand or None,
        use_oem_library=use_oem_library,
        active_sources=active_list,
    )

    extra_media = _collect_session_media(session_id, sources, active_sources=active_list, limit=3)
    result = await asyncio.to_thread(
        synthesize_answer,
        question=question,
        machine_profile=vision,
        target_chunks=target_chunks,
        other_gen_chunks=other_chunks,
        trust_tier=trust_tier,
        extra_media=extra_media or None,
    )

    return {
        "status": "verified",
        "session_id": session_id,
        "trust_tier": trust_tier,
        "confidence": confidence,
        "disclaimer": disclaimer,
        "identification": vision,
        "sources": sources,
        **result,
    }


@router.post("/clarify")
async def clarify_generation(req: ClarifyRequest):
    prior_session_id = (req.session_id or "").strip() or None
    trimmed_history = _trim_history(req.history)

    cache_key = None
    if not trimmed_history:
        cache_key = _clarify_cache_key(prior_session_id, req)
        cached = clarify_cache.get(cache_key)
        if cached is not None:
            return {
                **cached,
                "session_id": prior_session_id or cached.get("session_id") or str(uuid.uuid4()),
            }

    session_id = prior_session_id or str(uuid.uuid4())
    meta = load_session_meta(prior_session_id) if prior_session_id else {}
    sources: list[dict[str, Any]] = list(meta.get("sources") or [])
    vision = dict(meta.get("vision") or {})
    vision["machine_type"] = req.machine_type
    vision["visual_generation_guess"] = req.selected_generation
    if req.brand:
        vision["detected_brand"] = req.brand
    if req.model:
        vision["detected_model"] = req.model

    brand = req.brand or vision.get("detected_brand")
    target_chunks, other_chunks, trust_tier, disclaimer = await _retrieve_and_resolve(
        session_id=prior_session_id,
        machine_type=req.machine_type,
        generation=req.selected_generation,
        question=req.question,
        brand=brand,
        use_oem_library=req.use_oem_library,
        active_sources=req.active_sources,
    )

    include_media = (not trimmed_history) or _has_visual_cue(req.question)
    extra_media = (
        _collect_session_media(
            prior_session_id, sources, active_sources=req.active_sources, limit=2
        )
        if include_media
        else []
    )
    result = await asyncio.to_thread(
        synthesize_answer,
        question=req.question,
        machine_profile=vision,
        target_chunks=target_chunks,
        other_gen_chunks=other_chunks,
        trust_tier=trust_tier,
        extra_media=extra_media or None,
        history=trimmed_history,
    )

    payload = {
        "status": "verified",
        "session_id": session_id,
        "trust_tier": trust_tier,
        "confidence": 96,
        "disclaimer": disclaimer,
        "identification": vision,
        "sources": sources,
        **result,
    }
    if cache_key is not None:
        clarify_cache.set(cache_key, payload)
    return payload
