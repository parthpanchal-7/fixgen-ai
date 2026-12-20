import hashlib
import uuid
import fitz  # PyMuPDF
from app.db.chroma import get_manuals_collection, get_session_collection


def compute_pdf_hash(pdf_bytes: bytes) -> str:
    return hashlib.sha256(pdf_bytes).hexdigest()


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
    text = " ".join(text.split())
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks


def extract_pdf_chunks(
    pdf_bytes: bytes,
    filename: str,
    metadata_base: dict,
) -> tuple[list[str], list[str], list[dict]]:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    ids, documents, metadatas = [], [], []

    for page_idx, page in enumerate(doc, start=1):
        text = page.get_text("text")
        for chunk_idx, chunk in enumerate(chunk_text(text)):
            if len(chunk) < 40:
                continue
            ids.append(f"{filename}_{page_idx}_{chunk_idx}_{uuid.uuid4().hex[:8]}")
            documents.append(chunk)
            metadatas.append(
                {
                    **metadata_base,
                    "source": filename,
                    "page": page_idx,
                }
            )
    doc.close()
    return ids, documents, metadatas


def _add_in_batches(collection, ids: list[str], docs: list[str], metas: list[dict], batch_size: int = 100) -> None:
    for i in range(0, len(docs), batch_size):
        collection.add(
            ids=ids[i : i + batch_size],
            documents=docs[i : i + batch_size],
            metadatas=metas[i : i + batch_size],
        )


def index_oem_manual(
    pdf_bytes: bytes,
    filename: str,
    brand: str,
    model: str,
    machine_type: str,
    generation: str,
) -> int:
    ids, docs, metas = extract_pdf_chunks(
        pdf_bytes,
        filename,
        {
            "brand": (brand or "").strip().lower(),
            "model": model,
            "machine_type": machine_type,
            "generation": generation,
        },
    )
    if not docs:
        return 0
    collection = get_manuals_collection()
    _add_in_batches(collection, ids, docs, metas)
    return len(docs)


def index_session_manual(pdf_bytes: bytes, filename: str, collection_name: str) -> int:
    ids, docs, metas = extract_pdf_chunks(
        pdf_bytes,
        filename,
        {"brand": "user_uploaded", "model": "", "machine_type": "custom", "generation": "user"},
    )
    if not docs:
        return 0
    collection = get_session_collection(collection_name)
    _add_in_batches(collection, ids, docs, metas)
    return len(docs)


def inspect_pdf_for_notebook(pdf_bytes: bytes) -> dict:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        page_count = doc.page_count
        preview_parts = []
        for idx in range(min(2, page_count)):
            txt = (doc[idx].get_text("text") or "").strip()
            if txt:
                preview_parts.append(txt)
        preview_text = "\n\n".join(preview_parts)[:3000]

        scanned_page_png = None
        if page_count > 0 and page_count <= 3 and len(preview_text.strip()) < 80:
            pix = doc[0].get_pixmap(dpi=150)
            scanned_page_png = pix.tobytes("png")

        return {
            "page_count": page_count,
            "preview_text": preview_text,
            "scanned_page_png": scanned_page_png,
        }
    finally:
        doc.close()
