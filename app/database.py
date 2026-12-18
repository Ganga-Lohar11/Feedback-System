"""SQLite persistence layer for admins and participant feedback."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import Settings
from app.schemas import FeedbackCreate, FeedbackRecord
from app.services import build_feedback_record, compute_score_and_sentiment, hash_password


class Database:
    """Thread-safe SQLite wrapper for the Feedback System."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection with row_factory and commit/rollback handling."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self, settings: Settings) -> None:
        """Create tables if missing and ensure default admin user exists."""
        with self.connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS admins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    participant_name TEXT NOT NULL,
                    topics_covered TEXT NOT NULL,
                    resource_person_rating INTEGER NOT NULL,
                    theory_and_hands_on INTEGER NOT NULL,
                    exam_supportive INTEGER NOT NULL,
                    further_training_needed TEXT NOT NULL,
                    further_training_topic TEXT NOT NULL,
                    comments TEXT NOT NULL,
                    overall_score REAL NOT NULL,
                    sentiment TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

            existing = conn.execute(
                "SELECT id FROM admins WHERE username = ?",
                (settings.default_admin_username,),
            ).fetchone()
            if existing is None:
                now_iso = datetime.now(timezone.utc).isoformat()
                conn.execute(
                    "INSERT INTO admins (username, password_hash, created_at) VALUES (?, ?, ?)",
                    (
                        settings.default_admin_username,
                        hash_password(settings.default_admin_password),
                        now_iso,
                    ),
                )

    def get_admin_by_username(self, username: str) -> dict | None:
        """Fetch an admin record by username."""
        with self.connection() as conn:
            row = conn.execute(
                "SELECT id, username, password_hash, created_at FROM admins WHERE username = ?",
                (username,),
            ).fetchone()
            return dict(row) if row else None

    def insert_feedback(self, payload: FeedbackCreate) -> FeedbackRecord:
        """Score, classify, and persist a participant feedback entry."""
        overall_score, sentiment = compute_score_and_sentiment(payload)
        created_at = datetime.now(timezone.utc).isoformat()

        with self.connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO feedback (
                    participant_name,
                    topics_covered,
                    resource_person_rating,
                    theory_and_hands_on,
                    exam_supportive,
                    further_training_needed,
                    further_training_topic,
                    comments,
                    overall_score,
                    sentiment,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.participant_name,
                    payload.topics_covered.value,
                    payload.resource_person_rating,
                    payload.theory_and_hands_on,
                    payload.exam_supportive,
                    payload.further_training_needed.value,
                    payload.further_training_topic or "",
                    payload.comments or "",
                    overall_score,
                    sentiment,
                    created_at,
                ),
            )
            row = conn.execute(
                "SELECT * FROM feedback WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return build_feedback_record(dict(row))

    def list_feedback(self) -> list[FeedbackRecord]:
        """Return all feedback submissions ordered newest first."""
        with self.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM feedback ORDER BY id DESC"
            ).fetchall()
            return [build_feedback_record(dict(row)) for row in rows]
