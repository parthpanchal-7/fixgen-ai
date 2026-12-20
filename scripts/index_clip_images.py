"""
Computes CLIP (clip-ViT-B-32) embeddings for dataset/images/<machine>/<gen>/*
and stores them in the 'clip_refs' ChromaDB collection.
Run from the repository root: python scripts/index_clip_images.py
"""
import sys
from pathlib import Path
from PIL import Image
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.db.chroma import get_clip_collection

IMAGES_ROOT = ROOT / "dataset" / "images"
VALID_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def main():
    if not IMAGES_ROOT.exists():
        print("dataset/images/ not found. Run scripts/build_dataset.py first.")
        return

    print("Loading clip-ViT-B-32...")
    model = SentenceTransformer("clip-ViT-B-32")
    collection = get_clip_collection()

    indexed = 0
    for img_path in sorted(IMAGES_ROOT.rglob("*")):
        if img_path.suffix.lower() not in VALID_EXTS:
            continue
        parts = img_path.relative_to(IMAGES_ROOT).parts
        if len(parts) < 3:
            continue
        machine_type, gen_folder = parts[0], parts[1]
        if machine_type == "local_and_nameplates":
            continue
        generation = gen_folder.split("_")[0]

        try:
            img = Image.open(img_path).convert("RGB")
            vec = model.encode(img, normalize_embeddings=True).tolist()
            doc_id = f"{machine_type}_{gen_folder}_{img_path.name}"
            collection.upsert(
                ids=[doc_id],
                embeddings=[vec],
                metadatas=[
                    {
                        "machine_type": machine_type,
                        "generation": generation,
                        "folder": gen_folder,
                        "filename": img_path.name,
                    }
                ],
            )
            indexed += 1
        except Exception as e:
            print(f"  Skipped {img_path.name}: {e}")

    print(f"Done! Indexed {indexed} reference images into 'clip_refs'.")


if __name__ == "__main__":
    main()
