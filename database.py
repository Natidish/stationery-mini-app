import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional


class StationeryDatabase:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    full_name TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    doc_type TEXT NOT NULL,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
                """
            )
            conn.commit()

    def upsert_user(self, user_id: int, username: Optional[str], full_name: str) -> None:
        now = datetime.utcnow().isoformat()
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, username, full_name, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    full_name = excluded.full_name
                """,
                (user_id, username or "", full_name or "", now),
            )
            conn.commit()

    def save_document(self, user_id: int, doc_type: str, title: str, content: str) -> int:
        now = datetime.utcnow().isoformat()
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO documents (user_id, doc_type, title, content, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, doc_type, title, content, now),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def get_recent_documents(self, user_id: int, limit: int = 5) -> List[sqlite3.Row]:
        with self._get_connection() as conn:
            rows = conn.execute(
                """
                SELECT id, doc_type, title, content, created_at
                FROM documents
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return list(rows)

    def get_document_by_id(self, doc_id: int, user_id: int) -> Optional[sqlite3.Row]:
        with self._get_connection() as conn:
            row = conn.execute(
                """
                SELECT id, doc_type, title, content, created_at
                FROM documents
                WHERE id = ? AND user_id = ?
                """,
                (doc_id, user_id),
            ).fetchone()
            return row
