import io
from typing import Any
from app.config import settings
from app.db.chroma import get_clip_collection

_model = None
_clip_unavailable = False


def _get_model():
    global _model, _clip_unavailable
    if _clip_unavailable:
        return None
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer

            _model = SentenceTransformer("clip-ViT-B-32")
        except ImportError:
            _clip_unavailable = True
            return None
    return _model


def encode_image_bytes(image_bytes: bytes) -> list[float] | None:
    model = _get_model()
    if model is None:
        return None
    try:
        from PIL import Image
    except ImportError:
        return None
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    vec = model.encode(img, normalize_embeddings=True)
    return vec.tolist()


def query_similar_images(image_bytes: bytes, top_k: int = 3) -> list[dict[str, Any]]:
    if not settings.enable_clip:
        return []
    collection = get_clip_collection()
    if collection.count() == 0:
        return []

    embedding = encode_image_bytes(image_bytes)
    if embedding is None:
        return []
    results = collection.query(query_embeddings=[embedding], n_results=top_k)

    matches = []
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]
    for meta, dist in zip(metas, dists):
        similarity = round(max(0.0, 1.0 - float(dist)), 4)
        matches.append({**meta, "similarity": similarity})
    return matches
