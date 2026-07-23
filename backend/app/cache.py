"""SQLite-backed cache so 'daily digest' means daily, not 'refetch on every click'."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone


class NewsCache:
    def __init__(self, db_path: str, ttl_hours: int = 24):
        self.db_path = db_path
        self.ttl = timedelta(hours=ttl_hours)
        self._init_db()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS news_cache (
                    topic TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _key(topic: str) -> str:
        return topic.strip().lower()

    def get(self, topic: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT payload, created_at FROM news_cache WHERE topic = ?",
                (self._key(topic),),
            ).fetchone()
        if not row:
            return None
        payload, created_at = row
        created = datetime.fromisoformat(created_at)
        if datetime.now(timezone.utc) - created > self.ttl:
            return None
        return json.loads(payload)

    def set(self, topic: str, payload: dict) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO news_cache (topic, payload, created_at) VALUES (?, ?, ?)",
                (
                    self._key(topic),
                    json.dumps(payload, default=str),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
