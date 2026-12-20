from fastapi import APIRouter, Response
from app.config import settings
from app.db.chroma import get_manuals_collection, get_clip_collection

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return {
        "status": "ok",
        "model": settings.gemini_model,
        "clip_enabled": settings.enable_clip,
        "manual_chunks": get_manuals_collection().count(),
        "clip_refs": get_clip_collection().count(),
    }
