"""Typed LangGraph state schema for SeatLogic conversations."""

from __future__ import annotations

from typing import Any, TypedDict


class GraphState(TypedDict, total=False):
    session_id: str
    user_query: str
    rewritten_query: str
    rewrite_count: int
    intent: str  # rank_lookup | eligibility | rule_qa | simulation | mistake_check | what_if | mixed
    user_profile: dict[str, Any]
    messages: list[dict[str, str]]  # Bounded history window: [{"role": ..., "content": ...}]

    # Intermediate retrieval & deterministic tool outputs
    sql_results: dict[str, Any] | None
    graph_context: dict[str, Any] | None
    retrieved_docs: list[dict[str, Any]]
    simulation_output: dict[str, Any] | None
    retrieval_grade: str  # good | weak | irrelevant

    # Final output
    final_answer: str
    citations: list[dict[str, Any]]
    provider_used: str
    model_used: str
    degraded_mode: bool
    cache_hit: bool
