"""Lightweight per-IP rate limiter & safe error helpers for FastAPI."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse


class SimpleRateLimiter:
    """Sliding-window in-memory rate limiter (bounded per IP)."""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def is_allowed(self, client_key: str) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        q = self._buckets[client_key]
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True


def make_rate_limit_middleware(limiter: SimpleRateLimiter):
    async def rate_limit_middleware(request: Request, call_next):
        if request.url.path in {"/api/health", "/api/status", "/docs", "/openapi.json"}:
            return await call_next(request)
        client_ip = request.client.host if request.client else "unknown"
        if not limiter.is_allowed(client_ip):
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please wait a moment and try again."},
            )
        return await call_next(request)

    return rate_limit_middleware
