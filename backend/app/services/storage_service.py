import json
from pathlib import Path
from app.config import settings


def _session_dir(session_id: str) -> Path:
    clean_id = (session_id or "").strip()
    if not clean_id:
        raise ValueError("session_id must be a non-empty string")
    path = settings.temp_sessions_dir / clean_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_temp_file(session_id: str, name: str, data: bytes) -> Path:
    path = _session_dir(session_id) / name
    path.write_bytes(data)
    return path


def load_temp_file(session_id: str | None, name: str) -> bytes | None:
    clean_id = (session_id or "").strip()
    if not clean_id or not name:
        return None
    path = settings.temp_sessions_dir / clean_id / name
    return path.read_bytes() if path.exists() else None


def save_session_meta(session_id: str, meta: dict) -> None:
    path = _session_dir(session_id) / "meta.json"
    path.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load_session_meta(session_id: str | None) -> dict:
    clean_id = (session_id or "").strip()
    if not clean_id:
        return {}
    path = settings.temp_sessions_dir / clean_id / "meta.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))
