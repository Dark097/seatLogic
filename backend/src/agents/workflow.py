"""Compiles SeatLogic's LangGraph StateGraph with MemorySaver checkpointing."""

from __future__ import annotations

from typing import Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from src.agents.nodes import SeatLogicNodes
from src.agents.state import GraphState


def _route_after_classify(
    state: GraphState,
) -> Literal["query_sqlite", "retrieve_kg_and_chroma", "run_domain_engine", "query_sqlite_then_rag"]:
    intent = state.get("intent", "rule_qa")
    if intent == "rank_lookup":
        return "query_sqlite"
    if intent in {"simulation", "mistake_check", "what_if"}:
        return "run_domain_engine"
    if intent == "mixed":
        return "query_sqlite_then_rag"
    return "retrieve_kg_and_chroma"


def _route_after_grade(state: GraphState) -> Literal["rewrite_query", "synthesize_with_fallback"]:
    grade = state.get("retrieval_grade", "good")
    retries = int(state.get("rewrite_count", 0))
    if grade in {"weak", "irrelevant"} and retries < 1:
        return "rewrite_query"
    return "synthesize_with_fallback"


def build_workflow(nodes: SeatLogicNodes | None = None, checkpointer: MemorySaver | None = None):
    nodes = nodes or SeatLogicNodes()
    checkpointer = checkpointer or MemorySaver()

    def query_sqlite_then_rag(state: GraphState):
        sql_update = nodes.query_sqlite(state)
        merged = {**state, **sql_update}
        rag_update = nodes.retrieve_kg_and_chroma(merged)
        return {**sql_update, **rag_update}

    graph = StateGraph(GraphState)
    graph.add_node("classify_and_extract", nodes.classify_and_extract)
    graph.add_node("query_sqlite", nodes.query_sqlite)
    graph.add_node("retrieve_kg_and_chroma", nodes.retrieve_kg_and_chroma)
    graph.add_node("query_sqlite_then_rag", query_sqlite_then_rag)
    graph.add_node("grade_retrieval", nodes.grade_retrieval)
    graph.add_node("rewrite_query", nodes.rewrite_query)
    graph.add_node("run_domain_engine", nodes.run_domain_engine)
    graph.add_node("synthesize_with_fallback", nodes.synthesize_with_fallback)

    graph.add_edge(START, "classify_and_extract")
    graph.add_conditional_edges(
        "classify_and_extract",
        _route_after_classify,
        {
            "query_sqlite": "query_sqlite",
            "retrieve_kg_and_chroma": "retrieve_kg_and_chroma",
            "query_sqlite_then_rag": "query_sqlite_then_rag",
            "run_domain_engine": "run_domain_engine",
        },
    )

    graph.add_edge("query_sqlite", "synthesize_with_fallback")
    graph.add_edge("run_domain_engine", "synthesize_with_fallback")
    graph.add_edge("retrieve_kg_and_chroma", "grade_retrieval")
    graph.add_edge("query_sqlite_then_rag", "grade_retrieval")

    graph.add_conditional_edges(
        "grade_retrieval",
        _route_after_grade,
        {
            "rewrite_query": "rewrite_query",
            "synthesize_with_fallback": "synthesize_with_fallback",
        },
    )
    graph.add_edge("rewrite_query", "retrieve_kg_and_chroma")
    graph.add_edge("synthesize_with_fallback", END)

    return graph.compile(checkpointer=checkpointer)
