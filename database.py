import json
from datetime import datetime, timezone
from typing import Any, Optional
import psycopg
from psycopg.rows import dict_row


class StationeryDatabase:
    def __init__(self, db_url: str):
        if not db_url:
            raise ValueError("SUPABASE_DB_URL is missing.")
        self.db_url = db_url
        self._init_db()

    def _get_connection(self):
        return psycopg.connect(self.db_url, row_factory=dict_row)

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        user_id BIGINT PRIMARY KEY,
                        username TEXT,
                        first_name TEXT,
                        created_at TIMESTAMPTZ NOT NULL
                    );
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS documents (
                        id SERIAL PRIMARY KEY,
                        user_id BIGINT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                        doc_type TEXT NOT NULL,
                        extracted_text TEXT NOT NULL,
                        created_at TIMESTAMPTZ NOT NULL
                    );
                    """
                )
            conn.commit()

    def upsert_user(
        self,
        user_id: int,
        username: Optional[str],
        first_name: Optional[str],
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (user_id, username, first_name, created_at)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (user_id) DO UPDATE SET
                        username = EXCLUDED.username,
                        first_name = EXCLUDED.first_name;
                    """,
                    (user_id, username, first_name, now),
                )
            conn.commit()

    def save_document(
        self,
        user_id: int,
        doc_type: str,
        extracted_text: str,
        metadata: Optional[dict[str, Any]] = None,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        payload_text = extracted_text
        if metadata:
            payload_text = f"{extracted_text}\n\n[meta]: {json.dumps(metadata, ensure_ascii=False)}"
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO documents (user_id, doc_type, extracted_text, created_at)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (user_id, doc_type, payload_text, now),
                )
                row = cur.fetchone()
            conn.commit()
        return int(row["id"]) if row else 0

    def get_recent_documents(self, user_id: int, limit: int = 5) -> list[dict[str, Any]]:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, doc_type, extracted_text, created_at
                    FROM documents
                    WHERE user_id = %s
                    ORDER BY id DESC
                    LIMIT %s;
                    """,
                    (user_id, limit),
                )
                rows = cur.fetchall()
        return [dict(r) for r in rows]
