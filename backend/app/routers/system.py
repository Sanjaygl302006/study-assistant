from __future__ import annotations

from fastapi import APIRouter

from ..schemas import ModeUpdate
from ..services.mode_manager import mode_manager

router = APIRouter(prefix="/api/system", tags=["System & Mode"])


@router.get("/health")
def health():
    return {"status": "ok", "local_llm_enabled": False}


@router.get("/status")
def system_status():
    return mode_manager.status()


@router.post("/mode")
def set_mode(payload: ModeUpdate):
    mode_manager.set_mode(payload.mode)
    return mode_manager.status()
