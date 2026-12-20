import asyncio
from typing import Any
from google.genai import types
from app.db.chroma import get_manuals_collection, get_session_collection
from app.prompts.rag_prompt import build_rag_prompt
from app.services.genai_client import generate_gemini_json

QUERY_INCLUDE = ["documents", "metadatas", "distances"]


def _format_results(raw: dict) -> list[dict[str, Any]]:
    docs = raw.get("documents", [[]])[0]
    metas = raw.get("metadatas", [[]])[0]
    out = []
    for doc, meta in zip(docs, metas):
        out.append(
            {
                "text": doc,
                "source": meta.get("source", "manual"),
                "page": meta.get("page"),
                "generation": meta.get("generation", "unknown"),
                "brand": meta.get("brand", "unknown"),
            }
        )
    return out


def _query_target_chunks(
    collection,
    total: int,
    machine_type: str,
    generation: str,
    query: str,
    top_k: int,
    brand: str | None,
) -> tuple[list[dict[str, Any]], bool]:
    target_chunks: list[dict[str, Any]] = []
    used_fallback = False
    norm_brand = (brand or "").strip().lower()
    n_res = min(top_k, total)

    if norm_brand:
        try:
            brand_raw = collection.query(
                query_texts=[query],
                n_results=n_res,
                where={"$and": [{"brand": norm_brand}, {"generation": generation}]},
                include=QUERY_INCLUDE,
            )
            target_chunks = _format_results(brand_raw)
        except Exception:
            target_chunks = []

    if len(target_chunks) < 2:
        if norm_brand:
            used_fallback = True
        try:
            target_raw = collection.query(
                query_texts=[query],
                n_results=n_res,
                where={"$and": [{"machine_type": machine_type}, {"generation": generation}]},
                include=QUERY_INCLUDE,
            )
            fallback_chunks = _format_results(target_raw)
            seen_keys = {(c["source"], c["page"], c["text"]) for c in target_chunks}
            for chunk in fallback_chunks:
                key = (chunk["source"], chunk["page"], chunk["text"])
                if key not in seen_keys:
                    target_chunks.append(chunk)
                    seen_keys.add(key)
                if len(target_chunks) >= top_k:
                    break
        except Exception:
            pass

    return target_chunks, used_fallback


def _query_other_chunks(
    collection,
    total: int,
    machine_type: str,
    generation: str,
    query: str,
) -> list[dict[str, Any]]:
    try:
        other_raw = collection.query(
            query_texts=[query],
            n_results=min(3, total),
            where={"$and": [{"machine_type": machine_type}, {"generation": {"$ne": generation}}]},
            include=QUERY_INCLUDE,
        )
        return _format_results(other_raw)
    except Exception:
        return []


def query_dual_generation(
    machine_type: str,
    generation: str,
    query: str,
    top_k: int = 5,
    brand: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
    collection = get_manuals_collection()
    total = collection.count()
    if total == 0:
        return [], [], False

    target_chunks, used_fallback = _query_target_chunks(
        collection, total, machine_type, generation, query, top_k, brand
    )
    other_chunks = _query_other_chunks(collection, total, machine_type, generation, query)
    return target_chunks, other_chunks, used_fallback


async def query_dual_generation_async(
    machine_type: str,
    generation: str,
    query: str,
    top_k: int = 5,
    brand: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], bool]:
    collection = get_manuals_collection()
    total = await asyncio.to_thread(collection.count)
    if total == 0:
        return [], [], False

    (target_chunks, used_fallback), other_chunks = await asyncio.gather(
        asyncio.to_thread(
            _query_target_chunks,
            collection,
            total,
            machine_type,
            generation,
            query,
            top_k,
            brand,
        ),
        asyncio.to_thread(
            _query_other_chunks,
            collection,
            total,
            machine_type,
            generation,
            query,
        ),
    )
    return target_chunks, other_chunks, used_fallback


def query_session_manual(
    collection_name: str,
    query: str,
    top_k: int = 5,
    active_sources: list[str] | None = None,
) -> list[dict[str, Any]]:
    if active_sources is not None and len(active_sources) == 0:
        return []
    collection = get_session_collection(collection_name)
    total = collection.count()
    if total == 0:
        return []

    query_kwargs: dict[str, Any] = {
        "query_texts": [query],
        "n_results": min(top_k, total),
        "include": QUERY_INCLUDE,
    }
    if active_sources:
        where_filter = {"source": {"$in": active_sources}}
        try:
            matched = collection.get(where=where_filter, include=[])
            matched_count = len(matched.get("ids") or [])
        except Exception:
            matched_count = 0
        if matched_count == 0:
            return []
        query_kwargs["where"] = where_filter
        query_kwargs["n_results"] = min(top_k, matched_count)

    try:
        raw = collection.query(**query_kwargs)
        return _format_results(raw)
    except Exception:
        return []


def synthesize_answer(
    question: str,
    machine_profile: dict[str, Any],
    target_chunks: list[dict[str, Any]],
    other_gen_chunks: list[dict[str, Any]],
    trust_tier: str,
    extra_media: list[tuple[bytes, str]] | None = None,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    prompt = build_rag_prompt(
        question=question,
        machine_profile=machine_profile,
        target_chunks=target_chunks,
        other_gen_chunks=other_gen_chunks,
        trust_tier=trust_tier,
        history=history,
    )

    contents: list[Any] = []
    if extra_media:
        for blob, mime in extra_media:
            contents.append(types.Part.from_bytes(data=blob, mime_type=mime))
    contents.append(prompt)

    parsed = generate_gemini_json(contents, "synthesize_answer")

    seen = set()
    citations = []
    for c in target_chunks:
        key = (c["source"], c["page"])
        if key not in seen:
            seen.add(key)
            citations.append({"source": c["source"], "page": c["page"], "excerpt": c["text"]})

    raw_suggestions = parsed.get("suggested_questions") or []
    suggested_questions = [str(q).strip() for q in raw_suggestions if str(q).strip()][:3]

    return {
        "answer": parsed.get("answer", ""),
        "cross_gen_warnings": parsed.get("cross_gen_warnings", []),
        "citations": citations,
        "suggested_questions": suggested_questions,
    }
