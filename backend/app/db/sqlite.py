import json
import sqlite3
from typing import Any, Optional
from app.config import settings

MANUAL_COLUMNS = (
    "id, brand, model, machine_type, generation, filename, chunk_count, file_hash, created_at"
)
UNLISTED_COLUMNS = (
    "id, company_name, model_number, purchase_year, detected_machine_type, "
    "inferred_generation, motor_specs_json, has_manual, has_bill, session_collection, "
    "review_status, created_at"
)


def get_connection() -> sqlite3.Connection:
    settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.sqlite_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA temp_store=MEMORY;")
    conn.execute("PRAGMA cache_size=-8000;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        with conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS manuals (
                    id TEXT PRIMARY KEY,
                    brand TEXT NOT NULL,
                    model TEXT DEFAULT '',
                    machine_type TEXT NOT NULL,
                    generation TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    chunk_count INTEGER DEFAULT 0,
                    file_hash TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS unlisted_machines (
                    id TEXT PRIMARY KEY,
                    company_name TEXT,
                    model_number TEXT,
                    purchase_year INTEGER,
                    detected_machine_type TEXT,
                    inferred_generation TEXT,
                    motor_specs_json TEXT,
                    has_manual INTEGER DEFAULT 0,
                    has_bill INTEGER DEFAULT 0,
                    session_collection TEXT,
                    review_status TEXT DEFAULT 'pending_review',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(manuals);").fetchall()
            }
            if "file_hash" not in cols:
                conn.execute("ALTER TABLE manuals ADD COLUMN file_hash TEXT;")

            conn.executescript(
                """
                CREATE INDEX IF NOT EXISTS idx_manuals_type_gen ON manuals(machine_type, generation);
                CREATE INDEX IF NOT EXISTS idx_manuals_brand_gen ON manuals(brand, generation);
                CREATE INDEX IF NOT EXISTS idx_manuals_created ON manuals(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_manuals_hash ON manuals(file_hash);
                CREATE INDEX IF NOT EXISTS idx_unlisted_status_created ON unlisted_machines(review_status, created_at DESC);
                """
            )
    finally:
        conn.close()


def insert_manual(
    manual_id: str,
    brand: str,
    model: str,
    machine_type: str,
    generation: str,
    filename: str,
    chunk_count: int,
    file_hash: Optional[str] = None,
) -> None:
    conn = get_connection()
    try:
        with conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO manuals
                (id, brand, model, machine_type, generation, filename, chunk_count, file_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (manual_id, brand, model, machine_type, generation, filename, chunk_count, file_hash),
            )
    finally:
        conn.close()


def get_manual_by_hash(file_hash: str) -> Optional[dict[str, Any]]:
    if not file_hash:
        return None
    conn = get_connection()
    try:
        row = conn.execute(
            f"SELECT {MANUAL_COLUMNS} FROM manuals WHERE file_hash = ? LIMIT 1",
            (file_hash,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_manuals(limit: int = 100) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        rows = conn.execute(
            f"SELECT {MANUAL_COLUMNS} FROM manuals ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def save_unlisted_machine(
    session_id: str,
    profile: dict[str, Any],
    detected_machine_type: str,
    has_manual: bool,
    has_bill: bool,
    session_collection: Optional[str],
) -> None:
    conn = get_connection()
    try:
        with conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO unlisted_machines (
                    id, company_name, model_number, purchase_year,
                    detected_machine_type, inferred_generation, motor_specs_json,
                    has_manual, has_bill, session_collection, review_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_review')
                """,
                (
                    session_id,
                    profile.get("confirmed_company") or "Unbranded / Local",
                    profile.get("confirmed_model"),
                    profile.get("confirmed_year"),
                    detected_machine_type,
                    profile.get("inferred_generation") or "gen1",
                    json.dumps(profile.get("motor_specs") or {}),
                    int(has_manual),
                    int(has_bill),
                    session_collection,
                ),
            )
    finally:
        conn.close()


def list_pending_unlisted(limit: int = 100) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        rows = conn.execute(
            f"SELECT {UNLISTED_COLUMNS} FROM unlisted_machines ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
