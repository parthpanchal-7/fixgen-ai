"""
Removes expired temporary session folders and orphaned 'session_*' ChromaDB collections.
Run from the repository root: python scripts/cleanup_sessions.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.db.chroma import cleanup_expired_sessions


def main():
    removed = cleanup_expired_sessions()
    print(f"Cleanup complete: removed {removed} expired/orphaned session item(s).")


if __name__ == "__main__":
    main()
