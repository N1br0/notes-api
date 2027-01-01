"""Data access for notes: plain SQL on top of sqlite3."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,  -- ids of deleted notes are never reused
    title      TEXT NOT NULL,
    text       TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""


class NotesRepository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        # One short-lived connection per operation: FastAPI serves requests from
        # several threads, and sqlite3 connections should not be shared between them.
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:  # commits on success, rolls back on error
                yield conn
        finally:
            conn.close()  # `with conn` alone does not close it

    def create_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(SCHEMA)

    def list(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM notes ORDER BY id").fetchall()
        return [dict(row) for row in rows]

    def get(self, note_id: int) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
        return dict(row) if row else None

    def create(self, title: str, text: str) -> dict:
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            row = conn.execute(
                "INSERT INTO notes (title, text, created_at) VALUES (?, ?, ?) RETURNING *",
                (title, text, created_at),
            ).fetchone()
        return dict(row)

    def update(self, note_id: int, title: str, text: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "UPDATE notes SET title = ?, text = ? WHERE id = ? RETURNING *",
                (title, text, note_id),
            ).fetchone()
        return dict(row) if row else None

    def delete(self, note_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        return cursor.rowcount > 0
