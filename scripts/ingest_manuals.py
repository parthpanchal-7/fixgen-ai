"""
Walks dataset/manuals/<machine_type>/<gen>/*.pdf, parses text with PyMuPDF,
indexes chunks into backend/storage/chroma_db, and logs metadata in SQLite.
Run from the repository root: python scripts/ingest_manuals.py
"""
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.db.sqlite import get_manual_by_hash, init_db, insert_manual
from app.services.pdf_service import compute_pdf_hash, index_oem_manual

MANUALS_ROOT = ROOT / "dataset" / "manuals"

BRAND_PREFIX_MAP = {
    "precision_matthews": "precision matthews",
    "rongfu": "rong fu",
    "jyoti_cnc": "jyoti cnc",
    "shop_fox": "shop fox",
}


def _extract_brand(filename: str) -> str:
    stem = Path(filename).stem.lower()
    for prefix, mapped in BRAND_PREFIX_MAP.items():
        if stem == prefix or stem.startswith(f"{prefix}_"):
            return mapped.title()
    return filename.split("_")[0].title()


def main():
    init_db()
    if not MANUALS_ROOT.exists():
        print("dataset/manuals/ not found. Run scripts/build_dataset.py first.")
        return

    total_pdfs = 0
    total_chunks = 0

    for pdf_path in sorted(MANUALS_ROOT.rglob("*.pdf")):
        parts = pdf_path.relative_to(MANUALS_ROOT).parts
        if len(parts) < 3:
            continue
        machine_type, generation, filename = parts[0], parts[1], parts[2]
        brand = _extract_brand(filename)
        model = Path(filename).stem.replace("_", " ").title()

        print(f"[INGEST] {machine_type}/{generation}/{filename} ...")
        try:
            pdf_bytes = pdf_path.read_bytes()
            file_hash = compute_pdf_hash(pdf_bytes)
            existing = get_manual_by_hash(file_hash)
            if existing:
                print(f"  -> Already indexed ({existing['chunk_count']} chunks), skipping")
                continue

            chunks = index_oem_manual(
                pdf_bytes=pdf_bytes,
                filename=filename,
                brand=brand,
                model=model,
                machine_type=machine_type,
                generation=generation,
            )
            insert_manual(
                str(uuid.uuid4()),
                brand,
                model,
                machine_type,
                generation,
                filename,
                chunks,
                file_hash=file_hash,
            )
            total_pdfs += 1
            total_chunks += chunks
            print(f"  -> {chunks} chunks indexed")
        except Exception as e:
            print(f"  -> Failed: {e}")

    print(f"Finished! Indexed {total_pdfs} PDFs ({total_chunks} chunks).")


if __name__ == "__main__":
    main()
