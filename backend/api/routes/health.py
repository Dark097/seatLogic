"""Health and status endpoints for cold-start detection and monitoring."""

from __future__ import annotations

import time

from fastapi import APIRouter

from api.dependencies import container
from src.config.settings import settings

router = APIRouter(prefix="/api", tags=["health"])
_BOOT_TIME = time.monotonic()


@router.get("/health")
def health():
    return {
        "status": "ok",
        "uptime_seconds": int(time.monotonic() - _BOOT_TIME),
        "artifacts": {
            "sqlite_exists": settings.sqlite_db_path.exists(),
            "graph_exists": settings.graph_json_path.exists(),
            "chroma_exists": settings.chroma_db_path.exists(),
        },
    }


@router.get("/status")
def status():
    llm_health = container.nodes.llm_router.get_health()
    any_llm_ready = any(
        info["configured"] and info["cooldown_remaining_s"] == 0 for info in llm_health.values()
    )
    return {
        "mode": "live_llm" if any_llm_ready else "extractive_fallback",
        "active_sessions": container.sessions.active_count(),
        "cache_entries": len(container.nodes.cache),
        "providers": {
            name: {"configured": info["configured"], "cooldown_s": info["cooldown_remaining_s"]}
            for name, info in llm_health.items()
        },
    }
