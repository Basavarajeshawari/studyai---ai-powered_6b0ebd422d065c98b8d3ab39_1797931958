"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Central configuration for the StudyAI Flask backend."""

    FLASK_ENV: str = os.getenv("FLASK_ENV", "development")
    PORT: int = int(os.getenv("PORT", "5000"))
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
        ).split(",")
        if origin.strip()
    ]

    # Groq AI
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    # Storage (Firebase Firestore + Local JSON fallback)
    FIREBASE_CREDENTIALS_PATH: str = os.getenv("FIREBASE_CREDENTIALS_PATH", "")
    USE_LOCAL_STORAGE_FALLBACK: bool = (
        os.getenv("USE_LOCAL_STORAGE_FALLBACK", "true").lower() == "true"
    )
    LOCAL_DATA_DIR: Path = BASE_DIR / os.getenv("LOCAL_DATA_DIR", "data")

    # File Upload
    MAX_CONTENT_LENGTH: int = (
        int(os.getenv("MAX_CONTENT_LENGTH_MB", "10")) * 1024 * 1024
    )
