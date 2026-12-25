"""Integration tests for Phase 7 FastAPI endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_and_status():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert all(body["artifacts"].values())

    s = client.get("/api/status")
    assert s.status_code == 200
    assert s.json()["mode"] in {"live_llm", "extractive_fallback"}


def test_rank_options_and_history():
    r = client.post(
        "/api/ranks/options",
        json={"rank": 5000, "seat_type": "OPEN", "gender": "Gender-Neutral", "quotas": ["AI"], "lookback_years": 3},
    )
    assert r.status_code == 200
    assert r.json()["total_matches"] > 0

    h = client.get(
        "/api/ranks/history",
        params={"institute": "IIT Bombay", "program": "Computer Science", "quota": "AI"},
    )
    assert h.status_code == 200
    assert h.json()["found"] is False or len(h.json()["history"]) > 0


def test_simulate_check_and_what_if():
    safer = {
        "institute": "Indian Institute of Technology Delhi",
        "academic_program": "Civil Engineering (4 Years, Bachelor of Technology)",
        "quota": "AI",
    }
    dream = {
        "institute": "Indian Institute of Technology Bombay",
        "academic_program": "Computer Science and Engineering (4 Years, Bachelor of Technology)",
        "quota": "AI",
    }
    sim = client.post("/api/simulate", json={"rank": 50, "preferences": [dream, safer], "year": 2025})
    assert sim.status_code == 200
    assert sim.json()["final_allocation"]["allocation"]["institute"] == dream["institute"]

    chk = client.post("/api/check-choices", json={"rank": 50, "preferences": [safer, dream], "year": 2025})
    assert chk.status_code == 200
    assert chk.json()["mistake_count"] >= 1

    wi = client.post(
        "/api/what-if",
        json={"rank": 50, "original_preferences": [safer, dream], "new_preferences": [dream, safer], "year": 2025},
    )
    assert wi.status_code == 200
    assert wi.json()["outcome_changed"] is True


def test_chat_endpoint_returns_citations():
    r = client.post(
        "/api/chat",
        json={"session_id": "api-test-session", "message": "What is Freeze vs Float in 2026?"},
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["citations"]) > 0
    assert body["answer"]
