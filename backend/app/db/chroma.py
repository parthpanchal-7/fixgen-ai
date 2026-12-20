from collections import OrderedDict
import shutil
import threading
import time
import chromadb
from app.config import settings

_lock = threading.Lock()
_client = None
_manuals_col = None
_clip_col = None
_session_cols: OrderedDict[str, object] = OrderedDict()
_MAX_SESSION_CACHE = 32


def get_chroma_client() -> chromadb.PersistentClient:
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                settings.chroma_dir.mkdir(parents=True, exist_ok=True)
                _client = chromadb.PersistentClient(path=str(settings.chroma_dir))
    return _client


def get_manuals_collection():
    global _manuals_col
    if _manuals_col is None:
        with _lock:
            if _manuals_col is None:
                _manuals_col = get_chroma_client().get_or_create_collection(name="manuals")
    return _manuals_col


def get_clip_collection():
    global _clip_col
    if _clip_col is None:
        with _lock:
            if _clip_col is None:
                _clip_col = get_chroma_client().get_or_create_collection(
                    name="clip_refs",
                    metadata={"hnsw:space": "cosine"},
                )
    return _clip_col


def get_session_collection(name: str):
    with _lock:
        col = _session_cols.get(name)
        if col is not None:
            _session_cols.move_to_end(name)
            return col
        col = get_chroma_client().get_or_create_collection(name=name)
        _session_cols[name] = col
        if len(_session_cols) > _MAX_SESSION_CACHE:
            _session_cols.popitem(last=False)
        return col


def drop_session_collection_cache(name: str) -> None:
    with _lock:
        _session_cols.pop(name, None)


def warmup_chroma() -> None:
    try:
        col = get_manuals_collection()
        if col.count() > 0:
            col.query(query_texts=["warmup"], n_results=1, include=[])
    except Exception:
        pass


def cleanup_expired_sessions(max_age_seconds: int = 86400) -> int:
    removed = 0
    now = time.time()
    client = get_chroma_client()

    if settings.temp_sessions_dir.exists():
        for entry in settings.temp_sessions_dir.iterdir():
            if not entry.is_dir():
                continue
            try:
                latest_mtime = entry.stat().st_mtime
                for child in entry.rglob("*"):
                    try:
                        latest_mtime = max(latest_mtime, child.stat().st_mtime)
                    except OSError:
                        pass
                if (now - latest_mtime) > max_age_seconds:
                    shutil.rmtree(entry, ignore_errors=True)
                    col_name = f"session_{entry.name.replace('-', '_')}"
                    drop_session_collection_cache(col_name)
                    try:
                        client.delete_collection(col_name)
                    except Exception:
                        pass
                    removed += 1
            except OSError:
                continue

    try:
        collections = client.list_collections()
        for col in collections:
            col_name = col if isinstance(col, str) else getattr(col, "name", "")
            if not col_name.startswith("session_"):
                continue
            raw_id = col_name[len("session_") :]
            candidates = (
                settings.temp_sessions_dir / raw_id,
                settings.temp_sessions_dir / raw_id.replace("_", "-"),
            )
            if not any(c.exists() for c in candidates):
                drop_session_collection_cache(col_name)
                try:
                    client.delete_collection(col_name)
                    removed += 1
                except Exception:
                    pass
    except Exception:
        pass

    return removed
