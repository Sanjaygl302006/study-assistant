from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]

# Load backend/.env if present
load_dotenv(BACKEND_DIR / ".env")


class Settings:
    APP_NAME: str = "StudyMind AI"
    APP_VERSION: str = "2.0.0"

    # Database: MySQL primary; falls back to local SQLite if MySQL is not reachable
    DB_HOST: str = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT: int = int(os.getenv("DB_PORT", "3306"))
    DB_USER: str = os.getenv("DB_USER", "root")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")
    DB_NAME: str = os.getenv("DB_NAME", "studymind_ai")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    USE_SQLITE_FALLBACK: bool = os.getenv("USE_SQLITE_FALLBACK", "true").lower() == "true"

    # Security
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY", "studymind-dev-secret-change-in-production-bcs515b"
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_HOURS", "24"))

    # Google Gemini API (NEVER exposed to frontend)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_TEXT_MODEL: str = os.getenv("GEMINI_TEXT_MODEL", "gemini-helium")
    GEMINI_IMAGE_MODEL: str = os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")

    # Mode: auto | online | offline
    DEFAULT_APP_MODE: str = os.getenv("APP_MODE", "auto").lower()

    # Upload / capacity limits
    MAX_BATCH_FILES: int = int(os.getenv("MAX_BATCH_FILES", "50"))
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "25"))
    DEFAULT_SOURCE_CAPACITY: int = int(os.getenv("DEFAULT_SOURCE_CAPACITY", "1250"))
    AUTO_RETRAIN_THRESHOLD: int = int(os.getenv("AUTO_RETRAIN_THRESHOLD", "10"))

    # Storage paths
    STORAGE_DIR: Path = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))
    UPLOAD_DIR: Path = STORAGE_DIR / "uploads"
    IMAGE_DIR: Path = STORAGE_DIR / "images"
    MODEL_DIR: Path = STORAGE_DIR / "models"
    EXPORT_DIR: Path = STORAGE_DIR / "exports"
    SQLITE_PATH: Path = STORAGE_DIR / "studymind_ai.db"

    # CORS
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if o.strip()
    ]


settings = Settings()

for _d in (
    settings.STORAGE_DIR,
    settings.UPLOAD_DIR,
    settings.IMAGE_DIR,
    settings.MODEL_DIR,
    settings.EXPORT_DIR,
):
    _d.mkdir(parents=True, exist_ok=True)
