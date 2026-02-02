# app/app/services/db.py
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                          DATABASE SERVICE (SQLite)                            ║
╠══════════════════════════════════════════════════════════════════════════════╣
║ Manages persistent metadata for templates and datasets.                       ║
║                                                                               ║
║ PERSISTENCE STRATEGY:                                                         ║
║   - Documents/Assets are on File System (see storage.py)                      ║
║   - Metadata/Hierarchy/Editable states are in SQLite                          ║
║                                                                               ║
║ TABLES:                                                                       ║
║   1. templates: Doc metadata (name, JSON state, timestamp)                    ║
║   2. datasets: Excel metadata (name, fields, rows)                            ║
║                                                                               ║
║ CONCURRENCY:                                                                  ║
║   Uses a global threading.Lock to ensure thread-safe SQLite access.           ║
║                                                                               ║
║ OWNER: pranz.m(pranjalMedhi)                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .storage import BACKEND_ROOT

# Database location: app/catalogue.db
DB_PATH = BACKEND_ROOT / "catalogue.db"
_LOCK = threading.Lock()


def _connect() -> sqlite3.Connection:
    """Internal helper to establish a row-factory-enabled connection."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """
    Initialize database schema if it doesn't exist. Called on app startup.
    - templates table: Stores document editing state
    - datasets table: Stores uploaded Excel data rows and field headers
    """
    with _LOCK, _connect() as conn:
        # Template state table
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS templates (
                doc_id TEXT PRIMARY KEY,
                name TEXT,
                tpl_json TEXT NOT NULL,
                updated_at REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS datasets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id TEXT NOT NULL,
                name TEXT NOT NULL,
                fields_json TEXT NOT NULL,
                rows_json TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )
        conn.commit()


# ---------------- templates ----------------
def save_template_record(doc_id: str, tpl: Any, name: Optional[str] = None) -> None:
    payload = tpl.model_dump() if hasattr(tpl, "model_dump") else getattr(tpl, "dict", lambda: tpl)()
    raw = json.dumps(payload, ensure_ascii=False)
    now = time.time()
    with _LOCK, _connect() as conn:
        conn.execute(
            """
            INSERT INTO templates (doc_id, name, tpl_json, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(doc_id) DO UPDATE SET
                name=excluded.name,
                tpl_json=excluded.tpl_json,
                updated_at=excluded.updated_at
            """,
            (doc_id, name or doc_id, raw, now),
        )
        conn.commit()


def load_template_record(doc_id: str) -> Optional[Dict[str, Any]]:
    with _LOCK, _connect() as conn:
        row = conn.execute("SELECT doc_id, name, tpl_json, updated_at FROM templates WHERE doc_id=?", (doc_id,)).fetchone()
    if not row:
        return None
    try:
        tpl = json.loads(row["tpl_json"])
    except Exception:
        tpl = None
    return {"docId": row["doc_id"], "name": row["name"], "template": tpl, "updatedAt": row["updated_at"]}


def list_templates() -> List[Dict[str, Any]]:
    with _LOCK, _connect() as conn:
        rows = conn.execute("SELECT doc_id, name, updated_at FROM templates ORDER BY updated_at DESC").fetchall()
    return [{"docId": r["doc_id"], "name": r["name"], "updatedAt": r["updated_at"]} for r in rows]


# ---------------- datasets ----------------
def save_dataset(doc_id: str, name: str, fields: List[str], rows: List[Dict[str, Any]]) -> int:
    now = time.time()
    with _LOCK, _connect() as conn:
        cur = conn.execute(
            """
            INSERT INTO datasets (doc_id, name, fields_json, rows_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (doc_id, name, json.dumps(fields, ensure_ascii=False), json.dumps(rows, ensure_ascii=False), now),
        )
        conn.commit()
        return int(cur.lastrowid)


def get_dataset(dataset_id: int) -> Optional[Dict[str, Any]]:
    with _LOCK, _connect() as conn:
        row = conn.execute(
            "SELECT id, doc_id, name, fields_json, rows_json, created_at FROM datasets WHERE id=?",
            (dataset_id,),
        ).fetchone()
    if not row:
        return None
    try:
        fields = json.loads(row["fields_json"])
    except Exception:
        fields = []
    try:
        rows = json.loads(row["rows_json"])
    except Exception:
        rows = []
    return {
        "id": row["id"],
        "docId": row["doc_id"],
        "name": row["name"],
        "fields": fields,
        "rows": rows,
        "createdAt": row["created_at"],
    }


def list_datasets(doc_id: Optional[str] = None) -> List[Dict[str, Any]]:
    with _LOCK, _connect() as conn:
        if doc_id:
            rows = conn.execute(
                "SELECT id, doc_id, name, created_at FROM datasets WHERE doc_id=? ORDER BY created_at DESC",
                (doc_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, doc_id, name, created_at FROM datasets ORDER BY created_at DESC"
            ).fetchall()

def update_dataset_rows(dataset_id: int, rows: List[Dict[str, Any]]) -> None:
    now = time.time()
    with _LOCK, _connect() as conn:
        conn.execute(
            "UPDATE datasets SET rows_json=?, created_at=? WHERE id=?",
            (json.dumps(rows, ensure_ascii=False), now, dataset_id),
        )
        conn.commit()

