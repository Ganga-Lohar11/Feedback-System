"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "feedback_system.db"


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the feedback application."""

    db_path: Path
    secret_key: str
    default_admin_username: str
    default_admin_password: str
    session_max_age_seconds: int = 60 * 60 * 8


def get_settings() -> Settings:
    """Build settings from environment variables with safe local defaults."""
    return Settings(
        db_path=Path(os.getenv("FEEDBACK_DB_PATH", str(DEFAULT_DB_PATH))),
        secret_key=os.getenv("FEEDBACK_SECRET_KEY", "dev-feedback-secret-change-in-prod"),
        default_admin_username=os.getenv("ADMIN_USERNAME", "admin"),
        default_admin_password=os.getenv("ADMIN_PASSWORD", "admin123"),
    )
