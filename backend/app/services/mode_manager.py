from __future__ import annotations

import socket
import time
from typing import Any

from ..config import settings
from ..database import DB_BACKEND


class ModeManager:
    """Detects network connectivity and Gemini API key availability, managing auto/online/offline modes."""

    def __init__(self) -> None:
        self._mode_preference: str = settings.DEFAULT_APP_MODE  # auto | online | offline
        self._last_check: float = 0.0
        self._cached_internet: bool = False

    def set_mode(self, mode: str) -> str:
        if mode not in ("auto", "online", "offline"):
            raise ValueError("Mode must be one of: auto, online, offline")
        self._mode_preference = mode
        return self._mode_preference

    def get_mode_preference(self) -> str:
        return self._mode_preference

    def check_internet(self, force: bool = False) -> bool:
        now = time.time()
        if not force and (now - self._last_check) < 15:
            return self._cached_internet
        self._last_check = now
        try:
            with socket.create_connection(("8.8.8.8", 53), timeout=1.5):
                self._cached_internet = True
        except OSError:
            self._cached_internet = False
        return self._cached_internet

    def has_gemini_key(self) -> bool:
        return bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip())

    def get_effective_mode(self) -> str:
        if self._mode_preference == "offline":
            return "offline"
        internet = self.check_internet()
        has_key = self.has_gemini_key()
        if self._mode_preference == "online":
            return "online" if (internet and has_key) else "offline"
        # auto
        return "online" if (internet and has_key) else "offline"

    def is_online_ai_available(self) -> bool:
        return self.get_effective_mode() == "online"

    def status(self) -> dict[str, Any]:
        internet = self.check_internet()
        has_key = self.has_gemini_key()
        effective = self.get_effective_mode()
        try:
            import torch  # noqa: F401
            torch_available = True
        except Exception:
            torch_available = False
        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            ocr_available = True
        except Exception:
            ocr_available = False

        return {
            "app_name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "mode_preference": self._mode_preference,
            "effective_mode": effective,
            "internet_connected": internet,
            "gemini_key_configured": has_key,
            "gemini_text_model": settings.GEMINI_TEXT_MODEL,
            "gemini_image_model": settings.GEMINI_IMAGE_MODEL,
            "local_llm_enabled": False,
            "database_backend": DB_BACKEND,
            "torch_available": torch_available,
            "ocr_available": ocr_available,
            "max_batch_files": settings.MAX_BATCH_FILES,
            "default_source_capacity": settings.DEFAULT_SOURCE_CAPACITY,
        }


mode_manager = ModeManager()
