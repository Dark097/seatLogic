"""Deterministic JoSAA eligibility & quota checker backed by NetworkX GraphStore."""

from __future__ import annotations

from typing import Any

from src.storage.graph_store import GraphStore


class EligibilityChecker:
    def __init__(self, graph_store: GraphStore | None = None) -> None:
        self.graph_store = graph_store or GraphStore()

    def check_program_eligibility(
        self,
        institute: str,
        quota: str,
        seat_type: str,
        gender: str,
        candidate_gender: str = "Gender-Neutral",
    ) -> dict[str, Any]:
        ctx = self.graph_store.get_institute_context(institute)
        reasons: list[str] = []
        eligible = True

        if not ctx.get("matched_institute"):
            return {
                "found": False,
                "eligible": False,
                "reasons": [f"Institute '{institute}' was not found in the knowledge graph."],
                "rule_documents": [],
            }

        inst_type = ctx["institute_type"]
        valid_quotas = ctx["quotas"]

        if quota.upper() not in {q.upper() for q in valid_quotas}:
            eligible = False
            reasons.append(
                f"{ctx['matched_institute']} ({inst_type}) only supports quotas {valid_quotas}, not '{quota}'."
            )

        if inst_type == "IIT" and quota.upper() != "AI":
            eligible = False
            reasons.append("IITs allocate seats exclusively under the All India (AI) quota — no HS/OS state quota.")

        if candidate_gender == "Gender-Neutral" and gender == "Female-Only":
            eligible = False
            reasons.append("Female-Only (including Supernumerary) seats are restricted to female candidates.")

        return {
            "found": True,
            "institute": ctx["matched_institute"],
            "institute_type": inst_type,
            "eligible": eligible,
            "valid_quotas": valid_quotas,
            "reasons": reasons if reasons else ["No structural quota/gender restriction violated."],
            "rule_documents": ctx["rule_documents"],
        }
