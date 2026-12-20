from functools import lru_cache
import json
import logging
from typing import Any
from fastapi import HTTPException
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from app.config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_genai_client() -> genai.Client:
    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured in backend/.env.",
        )
    return genai.Client(api_key=settings.gemini_api_key)


def parse_gemini_json(text: str | None, operation: str = "gemini") -> dict[str, Any]:
    if not text or not text.strip():
        logger.error("Gemini returned an empty response during %s", operation)
        raise HTTPException(
            status_code=502,
            detail=f"Gemini returned an empty response during {operation}.",
        )
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        logger.exception("Invalid JSON from Gemini during %s: %s", operation, cleaned[:300])
        raise HTTPException(
            status_code=502,
            detail=f"Gemini returned invalid JSON during {operation}: {exc.msg}",
        ) from exc


def generate_gemini_json(contents: list[Any], operation: str = "gemini") -> dict[str, Any]:
    client = get_genai_client()
    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=contents,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    except genai_errors.APIError as exc:
        logger.exception("Gemini API error during %s", operation)
        raise HTTPException(
            status_code=502,
            detail=f"Gemini API error ({exc.code}): {exc.message or str(exc)}",
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error calling Gemini during %s", operation)
        raise HTTPException(
            status_code=502,
            detail=f"Gemini request failed during {operation}: {exc}",
        ) from exc
    return parse_gemini_json(response.text, operation=operation)
