"""Unit & integration tests for Phase 5: LLM Router, Cache, LangGraph & CLI fallback."""

from __future__ import annotations

from src.agents.nodes import SeatLogicNodes
from src.agents.query_classifier import classify_intent, extract_profile_updates
from src.agents.workflow import build_workflow
from src.llm.providers import LLMResponse, ProviderError
from src.llm.router import LLMRouter
from src.storage.cache_store import QueryCache


class _FakeProvider:
    def __init__(self, name: str, fail_code: int | None = None, text: str = "Mock answer") -> None:
        self.name = name
        self.model = f"{name}-mock"
        self.fail_code = fail_code
        self.text = text
        self.calls = 0

    def is_configured(self) -> bool:
        return True

    def generate(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        self.calls += 1
        if self.fail_code is not None:
            raise ProviderError(self.name, self.fail_code, f"Simulated HTTP {self.fail_code}")
        return LLMResponse(text=self.text, provider=self.name, model=self.model)


def test_query_classifier_and_profile_extraction():
    assert classify_intent("Which options would have been available with my rank 12000 in last 3 years?") == "rank_lookup"
    assert classify_intent("Which eligibility rule prevents me from selecting IIT Bombay?") == "eligibility"
    assert classify_intent("What if I change my preference order?") == "what_if"
    assert classify_intent("Check my choice-filling list for mistakes") == "mistake_check"

    p = extract_profile_updates("My rank is 4500 OBC-NCL female in IIT Bombay AI quota 2025")
    assert p["rank"] == 4500
    assert p["seat_type"] == "OBC-NCL"
    assert p["gender"] == "Female-Only"
    assert p["quota_focus"] == "AI"
    assert p["year_focus"] == 2025


def test_llm_router_fallback_on_429_and_circuit_breaker():
    gemini = _FakeProvider("gemini", fail_code=429)
    groq = _FakeProvider("groq", text="Answered by Groq")
    router = LLMRouter(providers=[gemini, groq], max_retries=1, cooldown_seconds=60)

    res1 = router.synthesize("sys", "usr", "What is Float?")
    assert res1.provider_used == "groq"
    assert res1.degraded_mode is False
    assert gemini.calls == 1  # Immediately tripped on 429

    res2 = router.synthesize("sys", "usr", "What is Slide?")
    assert res2.provider_used == "groq"
    assert gemini.calls == 1  # Skipped due to active cooldown


def test_llm_router_all_fail_uses_extractive_fallback():
    p1 = _FakeProvider("gemini", fail_code=429)
    p2 = _FakeProvider("groq", fail_code=503)
    router = LLMRouter(providers=[p1, p2], max_retries=0, cooldown_seconds=60)

    res = router.synthesize(
        "sys",
        "usr",
        "What is Freeze vs Float?",
        retrieved_docs=[{
            "score": 0.72,
            "text": "Freeze means accepting the allotted seat and not participating in further rounds.",
            "metadata": {"doc_id": "business_rules_2026", "page_num": 54},
        }],
    )
    assert res.degraded_mode is True
    assert res.provider_used == "extractive_fallback"
    assert "business_rules_2026, p. 54" in res.answer


def test_cache_exact_and_lru_bound():
    cache = QueryCache(max_entries=2)
    cache.set("What is Float?", {"final_answer": "A1"}, year=2026, scope="global")
    assert cache.get("  what is float?! ", year=2026, scope="global")["final_answer"] == "A1"

    cache.set("Q2", {"final_answer": "A2"}, year=2026, scope="global")
    cache.set("Q3", {"final_answer": "A3"}, year=2026, scope="global")
    assert len(cache) == 2
    assert cache.get("What is Float?", year=2026, scope="global") is None  # Evicted


def test_langgraph_workflow_end_to_end_extractive():
    p1 = _FakeProvider("gemini", fail_code=429)
    nodes = SeatLogicNodes(llm_router=LLMRouter(providers=[p1], max_retries=0))
    app = build_workflow(nodes=nodes)
    cfg = {"configurable": {"thread_id": "test-session-1"}}

    # 1. Rank question
    r1 = app.invoke(
        {"user_query": "Which options were available with my rank 5000 OPEN in the last 3 years?"},
        config=cfg,
    )
    assert r1["intent"] == "rank_lookup"
    assert r1["degraded_mode"] is True
    assert "Historical Options" in r1["final_answer"]

    # 2. Rule question (verifies ChromaDB + citations + MemorySaver state continuity)
    r2 = app.invoke(
        {"user_query": "What is the difference between Freeze, Float, and Slide?"},
        config=cfg,
    )
    assert r2["intent"] == "rule_qa"
    assert len(r2["citations"]) > 0
    assert r2["user_profile"].get("rank") == 5000  # Remembered from turn 1!
