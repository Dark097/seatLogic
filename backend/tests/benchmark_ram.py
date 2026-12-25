"""Full-stack query-only RAM & concurrency benchmark for Render Free (512 MB limit).

Target peak RSS: < 400 MB (leaves ~112 MB headroom for OS spikes).
Run in a fresh process:
    python -m tests.benchmark_ram
"""

from __future__ import annotations

import concurrent.futures
import time

import psutil
from fastapi.testclient import TestClient

proc = psutil.Process()


def rss_mb() -> float:
    return round(proc.memory_info().rss / (1024 * 1024), 1)


def main() -> None:
    peak = rss_mb()
    print(f"[0] Baseline Python RSS:              {peak} MB")

    from api.main import app

    client = TestClient(app)
    r_mb = rss_mb()
    peak = max(peak, r_mb)
    print(f"[1] After importing FastAPI app:      {r_mb} MB")

    client.get("/api/health")
    r_mb = rss_mb()
    peak = max(peak, r_mb)
    print(f"[2] After GET /api/health:            {r_mb} MB")

    t0 = time.perf_counter()
    client.post(
        "/api/ranks/options",
        json={"rank": 10000, "seat_type": "OPEN", "gender": "Gender-Neutral", "lookback_years": 7, "limit": 30},
    )
    sql_ms = round((time.perf_counter() - t0) * 1000, 1)
    r_mb = rss_mb()
    peak = max(peak, r_mb)
    print(f"[3] After 7-yr SQLite options ({sql_ms}ms): {r_mb} MB")

    t1 = time.perf_counter()
    client.post(
        "/api/chat",
        json={"session_id": "bench-1", "message": "What is the difference between Freeze Float and Slide in 2026?"},
    )
    chat_ms = round((time.perf_counter() - t1) * 1000, 1)
    r_mb = rss_mb()
    peak = max(peak, r_mb)
    print(f"[4] After cold RAG /api/chat ({chat_ms}ms): {r_mb} MB")

    # 5 concurrent user requests
    def _hit(i: int):
        return client.post(
            "/api/chat",
            json={"session_id": f"bench-c-{i}", "message": f"Which eligibility rules apply to IIT Bombay in 202{i % 6 + 1}?"},
        ).status_code

    t2 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        codes = list(ex.map(_hit, range(5)))
    conc_ms = round((time.perf_counter() - t2) * 1000, 1)
    r_mb = rss_mb()
    peak = max(peak, r_mb)
    print(f"[5] After 5 concurrent chats ({conc_ms}ms, codes={codes}): {r_mb} MB")

    verdict = "PASS (<400 MB target)" if peak < 400.0 else "EXCEEDS 400 MB TARGET — TRIGGER CONTINGENCY REVIEW"
    print(f"\nPEAK RSS: {peak} MB | Verdict: {verdict}")


if __name__ == "__main__":
    main()
