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
    sqlite_path = settings.sqlite_db_path
    sqlite_size_mb = (
        round(sqlite_path.stat().st_size / (1024 * 1024), 2) if sqlite_path.exists() else 0.0
    )
    sqlite_rows = 0
    sqlite_error = None
    if sqlite_path.exists():
        try:
            sqlite_rows = len(container.nodes.sqlite_repo.get_available_years())
        except Exception as exc:
            sqlite_error = f"{type(exc).__name__}: {exc}"

    return {
        "status": "ok" if sqlite_error is None else "degraded",
        "uptime_seconds": int(time.monotonic() - _BOOT_TIME),
        "sqlite_size_mb": sqlite_size_mb,
        "sqlite_years_count": sqlite_rows,
        "sqlite_error": sqlite_error,
        "artifacts": {
            "sqlite_exists": sqlite_path.exists(),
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
