"""
Configuration loader for the MindNest backend.

Reads environment variables from the project's .env file
and provides safe, centralized settings for Gemini AI, SQLite,
server networking, and optional SMTP email for password reset codes.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Resolve the root project folder (mindnest/)
BASE_DIR: Path = Path(__file__).resolve().parent.parent

# Load environment variables from mindnest/.env
ENV_PATH: Path = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def _resolve_database_path() -> Path:
    """Resolve the SQLite database path relative to the project root."""
    raw_path = os.getenv("DATABASE_PATH", "data/mindnest.db").strip()
    db_path = Path(raw_path)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path
    return db_path


@dataclass(frozen=True)
class Settings:
    """Centralized application settings loaded from .env."""

    APP_NAME: str = "MindNest"
    APP_TAGLINE: str = "Learn it. Remember it. Master it."
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    DATABASE_PATH: Path = _resolve_database_path()
    BACKEND_HOST: str = os.getenv("BACKEND_HOST", "127.0.0.1").strip()
    BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000").strip())
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").strip()
    APP_ENV: str = os.getenv("APP_ENV", "development").strip()

    # Optional SMTP settings for sending real Forgot Password verification emails
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com").strip()
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587").strip())
    SMTP_EMAIL: str = os.getenv("SMTP_EMAIL", "").strip()
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "").strip()

    def is_gemini_configured(self) -> bool:
        """Return True if a real Gemini API key appears to be set."""
        placeholders = {
            "",
            "your_google_gemini_api_key_here",
            "PASTE_YOUR_ACTUAL_GEMINI_API_KEY_HERE",
        }
        return self.GEMINI_API_KEY not in placeholders

    def is_smtp_configured(self) -> bool:
        """Return True if SMTP credentials are configured for sending real emails."""
        return bool(self.SMTP_EMAIL and self.SMTP_PASSWORD)


# Single shared settings instance imported across the backend
settings = Settings()