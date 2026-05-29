import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock


class DatabaseLogger:
    """Writes user action events to a local SQLite database."""

    def __init__(self, db_path: str) -> None:
        self.db_path = Path(db_path)
        self._lock = Lock()

    def init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_action_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    action TEXT NOT NULL,
                    session_id TEXT,
                    mode TEXT,
                    details TEXT
                )
                """
            )
            conn.commit()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        try:
            yield conn
        finally:
            conn.close()

    def log(
        self,
        action: str,
        *,
        session_id: str | None = None,
        mode: str | None = None,
        details: dict | None = None,
    ) -> None:
        created_at = datetime.now(timezone.utc).isoformat()
        details_json = json.dumps(details, ensure_ascii=False) if details else None

        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO user_action_logs (created_at, action, session_id, mode, details)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (created_at, action, session_id, mode, details_json),
                )
                conn.commit()


from app.config import settings

database_logger = DatabaseLogger(settings.sqlite_db_path)
