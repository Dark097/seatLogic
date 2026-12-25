"""Modular LangGraph node functions for SeatLogic's Hybrid GraphRAG workflow."""

from __future__ import annotations

import json
from typing import Any

from src.agents.query_classifier import classify_intent, extract_profile_updates
from src.agents.state import GraphState
from src.config.prompts import (
    REWRITE_EXPANSION_TERMS,
    SYSTEM_SYNTHESIS_PROMPT,
    build_synthesis_user_prompt,
)
from src.config.settings import settings
from src.domain.eligibility import EligibilityChecker
from src.domain.mistake_detector import ChoiceMistakeDetector
from src.domain.rank_analyzer import RankAnalyzer
from src.domain.simulator import AdmissionSimulator
from src.llm.router import LLMRouter
from src.storage.cache_store import QueryCache
from src.storage.graph_store import GraphStore
from src.storage.sqlite_repo import SQLiteRepo
from src.storage.vector_store import VectorStore


class SeatLogicNodes:
    """Bundles lazy-initialized dependencies so nodes stay clean and testable."""

    def __init__(
        self,
        vector_store: VectorStore | None = None,
        graph_store: GraphStore | None = None,
        sqlite_repo: SQLiteRepo | None = None,
        llm_router: LLMRouter | None = None,
        cache: QueryCache | None = None,
    ) -> None:
        self.vector_store = vector_store or VectorStore()
        self.graph_store = graph_store or GraphStore()
        self.sqlite_repo = sqlite_repo or SQLiteRepo()
        self.rank_analyzer = RankAnalyzer(self.sqlite_repo)
        self.simulator = AdmissionSimulator(self.sqlite_repo)
        self.mistake_detector = ChoiceMistakeDetector(self.sqlite_repo)
        self.eligibility_checker = EligibilityChecker(self.graph_store)
        self.llm_router = llm_router or LLMRouter()
        self.cache = cache or QueryCache()

    def classify_and_extract(self, state: GraphState) -> dict[str, Any]:
        query = state.get("user_query", "").strip()
        profile = extract_profile_updates(query, state.get("user_profile"))
        intent = classify_intent(query)
        return {
            "intent": intent,
            "user_profile": profile,
            "rewrite_count": 0,
            "rewritten_query": "",
            "sql_results": None,
            "graph_context": None,
            "retrieved_docs": [],
            "simulation_output": None,
            "cache_hit": False,
        }

    def query_sqlite(self, state: GraphState) -> dict[str, Any]:
        profile = state.get("user_profile", {})
        rank = profile.get("rank")
        seat_type = profile.get("seat_type", "OPEN")
        gender = profile.get("gender", "Gender-Neutral")
        quota = profile.get("quota_focus")
        quotas = [quota] if quota else None
        inst = profile.get("institute_focus")

        if rank is not None:
            res = self.rank_analyzer.find_available_options(
                rank=int(rank),
                seat_type=seat_type,
                gender=gender,
                quotas=quotas,
                lookback_years=3,
                limit=15,
            )
            return {"sql_results": res}

        if inst:
            res = self.rank_analyzer.analyze_trend(
                institute=inst,
                academic_program="Computer Science",
                seat_type=seat_type,
                gender=gender,
                quota=quota,
            )
            return {"sql_results": res}

        return {"sql_results": None}

    def retrieve_kg_and_chroma(self, state: GraphState) -> dict[str, Any]:
        query = state.get("rewritten_query") or state.get("user_query", "")
        profile = state.get("user_profile", {})
        year = profile.get("year_focus")

        # Filter by exact year when present in our official PDF corpus (2021-2026)
        year_filter = year if year in {2021, 2022, 2023, 2024, 2025, 2026} else None
        hits = self.vector_store.search(query=query, top_k=4, year=year_filter)

        graph_ctx = None
        inst = profile.get("institute_focus")
        if inst:
            if profile.get("quota_focus"):
                graph_ctx = self.eligibility_checker.check_program_eligibility(
                    institute=inst,
                    quota=profile["quota_focus"],
                    seat_type=profile.get("seat_type", "OPEN"),
                    gender=profile.get("gender", "Gender-Neutral"),
                )
            else:
                graph_ctx = self.graph_store.get_institute_context(inst)

        return {"retrieved_docs": hits, "graph_context": graph_ctx}

    def grade_retrieval(self, state: GraphState) -> dict[str, Any]:
        docs = state.get("retrieved_docs") or []
        if not docs:
            return {"retrieval_grade": "irrelevant"}
        top_score = float(docs[0].get("score", 0.0))
        if top_score >= 0.58:
            return {"retrieval_grade": "good"}
        if top_score >= 0.40:
            return {"retrieval_grade": "weak"}
        return {"retrieval_grade": "irrelevant"}

    def rewrite_query(self, state: GraphState) -> dict[str, Any]:
        original = state.get("user_query", "")
        low = original.lower()
        extras = [exp for key, exp in REWRITE_EXPANSION_TERMS.items() if key in low]
        expanded = f"{original} {' '.join(extras)}".strip() if extras else f"JoSAA business rules eligibility {original}"
        return {
            "rewritten_query": expanded,
            "rewrite_count": int(state.get("rewrite_count", 0)) + 1,
        }

    def run_domain_engine(self, state: GraphState) -> dict[str, Any]:
        intent = state.get("intent", "")
        profile = state.get("user_profile", {})
        rank = profile.get("rank")
        prefs = profile.get("preference_list") or []
        year = int(profile.get("year_focus") or 2025)
        seat_type = profile.get("seat_type", "OPEN")
        gender = profile.get("gender", "Gender-Neutral")

        if rank is None or not prefs:
            return {
                "simulation_output": {
                    "mistake_count": 0,
                    "mistakes": [{
                        "code": "MISSING_INPUT",
                        "severity": "info",
                        "message": "Please provide your rank and a preference list to run simulation or mistake checks.",
                    }],
                }
            }

        if intent == "mistake_check":
            out = self.mistake_detector.inspect(int(rank), prefs, year=year, seat_type=seat_type, gender=gender)
        elif intent == "what_if":
            alt_prefs = profile.get("alt_preference_list") or list(reversed(prefs))
            out = self.simulator.what_if_reorder(int(rank), prefs, alt_prefs, year=year, seat_type=seat_type, gender=gender)
        else:
            out = self.simulator.simulate(int(rank), prefs, year=year, seat_type=seat_type, gender=gender)

        return {"simulation_output": out}

    def synthesize_with_fallback(self, state: GraphState) -> dict[str, Any]:
        question = state.get("user_query", "")
        intent = state.get("intent", "rule_qa")
        profile = state.get("user_profile", {})
        sql_results = state.get("sql_results")
        graph_context = state.get("graph_context")
        sim_output = state.get("simulation_output")
        docs = state.get("retrieved_docs") or []

        citations = [
            {
                "doc_id": d["metadata"].get("doc_id"),
                "title": d["metadata"].get("title"),
                "year": d["metadata"].get("year"),
                "page_num": d["metadata"].get("page_num"),
                "section_heading": d["metadata"].get("section_heading"),
                "source_url": d["metadata"].get("source_url"),
                "score": d.get("score"),
            }
            for d in docs
        ]

        # Stateless rule Q&A can use global exact cache (zero LLM calls!)
        is_stateless = intent == "rule_qa" and not profile.get("rank")
        year_key = profile.get("year_focus")
        if is_stateless:
            cached = self.cache.get(question, year=year_key, scope="global")
            if cached is not None:
                return {**cached, "cache_hit": True}

        # Build concise context string to minimize free-tier token consumption
        ctx_parts: list[str] = []
        if sql_results:
            ctx_parts.append("SQL_RESULTS:\n" + json.dumps(sql_results, ensure_ascii=False)[:2500])
        if graph_context:
            ctx_parts.append("GRAPH_CONTEXT:\n" + json.dumps(graph_context, ensure_ascii=False)[:1200])
        if sim_output:
            ctx_parts.append("SIMULATION_OUTPUT:\n" + json.dumps(sim_output, ensure_ascii=False)[:2000])
        if docs:
            doc_lines = []
            for d in docs[:4]:
                m = d["metadata"]
                doc_lines.append(f"[{m['doc_id']}, p. {m['page_num']}] {d['text'][:900]}")
            ctx_parts.append("OFFICIAL_DOC_EXCERPTS:\n" + "\n\n".join(doc_lines))

        history = state.get("messages") or []
        trimmed_history = history[-(settings.max_history_turns * 2) :]
        history_str = "\n".join(f"{m['role']}: {m['content'][:250]}" for m in trimmed_history[-4:])

        user_prompt = build_synthesis_user_prompt(
            question=question,
            context_block="\n\n".join(ctx_parts) or "No matching records found.",
            user_profile=profile,
            history_summary=history_str,
        )

        res = self.llm_router.synthesize(
            system_prompt=SYSTEM_SYNTHESIS_PROMPT,
            user_prompt=user_prompt,
            question=question,
            sql_results=sql_results,
            graph_context=graph_context,
            simulation_output=sim_output,
            retrieved_docs=docs,
        )

        updated_messages = list(trimmed_history) + [
            {"role": "user", "content": question},
            {"role": "assistant", "content": res.answer[:600]},
        ]
        updated_messages = updated_messages[-(settings.max_history_turns * 2) :]

        out_payload = {
            "final_answer": res.answer,
            "citations": citations,
            "provider_used": res.provider_used,
            "model_used": res.model_used,
            "degraded_mode": res.degraded_mode,
            "messages": updated_messages,
            "cache_hit": False,
        }

        if is_stateless and not res.degraded_mode:
            self.cache.set(question, out_payload, year=year_key, scope="global")

        return out_payload
