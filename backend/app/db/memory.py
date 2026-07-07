"""SQLite-backed chat memory: sessions and messages."""

from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path
from typing import Any

from app.config import settings

DB_PATH = settings.DATA_DIR / "app.db"


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = _get_conn()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            )
        """)
        conn.commit()
    finally:
        conn.close()


def create_session() -> str:
    """Create a new chat session; returns session_id."""
    import datetime
    session_id = str(uuid.uuid4())
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO sessions (id, created_at) VALUES (?, ?)",
            (session_id, datetime.datetime.utcnow().isoformat()),
        )
        conn.commit()
        return session_id
    finally:
        conn.close()


def add_message(session_id: str, role: str, content: str) -> None:
    """Append a message to a session."""
    import datetime
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, datetime.datetime.utcnow().isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def get_messages(session_id: str, limit: int = 50) -> list[dict[str, Any]]:
    """Return messages for a session, oldest first."""
    conn = _get_conn()
    try:
        cur = conn.execute(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id ASC LIMIT ?",
            (session_id, limit),
        )
        return [{"role": row["role"], "content": row["content"]} for row in cur.fetchall()]
    finally:
        conn.close()


def session_exists(session_id: str) -> bool:
    """Return True if the session exists."""
    conn = _get_conn()
    try:
        cur = conn.execute("SELECT 1 FROM sessions WHERE id = ?", (session_id,))
        return cur.fetchone() is not None
    finally:
        conn.close()
