"""Bounded multi-user session registry with TTL eviction (RAM-safe)."""

from __future__ import annotations

import time
from collections import OrderedDict

from src.config.settings import settings


class SessionManager:
    def __init__(self, max_sessions: int | None = None, ttl_minutes: int | None = None) -> None:
        self.max_sessions = max_sessions or settings.max_active_sessions
        self.ttl_seconds = (ttl_minutes or settings.session_ttl_minutes) * 60
        self._sessions: OrderedDict[str, float] = OrderedDict()

    def touch(self, session_id: str) -> None:
        now = time.monotonic()
        self._evict_expired(now)
        self._sessions[session_id] = now
        self._sessions.move_to_end(session_id)
        while len(self._sessions) > self.max_sessions:
            self._sessions.popitem(last=False)

    def _evict_expired(self, now: float) -> None:
        cutoff = now - self.ttl_seconds
        expired = [sid for sid, ts in self._sessions.items() if ts < cutoff]
        for sid in expired:
            self._sessions.pop(sid, None)

    def active_count(self) -> int:
        self._evict_expired(time.monotonic())
        return len(self._sessions)
