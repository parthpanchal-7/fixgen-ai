from typing import Any
from google.genai import types
from app.prompts.vision_prompt import VISION_SYSTEM_PROMPT
from app.prompts.fusion_prompt import build_fusion_prompt
from app.services.genai_client import generate_gemini_json


def identify_from_sources(
    media_parts: list[tuple[bytes, str]],
    text_snippets: list[str],
) -> dict[str, Any]:
    contents: list[Any] = [
        types.Part.from_bytes(data=blob, mime_type=mime)
        for blob, mime in media_parts
    ]
    if text_snippets:
        joined = "\n\n---\n\n".join(s for s in text_snippets if s and s.strip())
        if joined:
            contents.append(f"=== EXTRACTED DOCUMENT TEXT (BILLS / MANUAL PREVIEWS) ===\n{joined}")
    contents.append(VISION_SYSTEM_PROMPT)
    return generate_gemini_json(contents, "identify_from_sources")


def fuse_local_machine_evidence(
    evidence_items: list[tuple[bytes, str]],
    company_name: str,
    model_number: str | None,
    purchase_year: int | None,
) -> dict[str, Any]:
    parts: list[Any] = [
        types.Part.from_bytes(data=blob, mime_type=mime)
        for blob, mime in evidence_items
    ]
    parts.append(build_fusion_prompt(company_name, model_number, purchase_year))
    return generate_gemini_json(parts, "fuse_local_machine_evidence")
