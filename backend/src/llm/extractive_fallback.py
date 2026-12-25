"""Zero-LLM extractive fallback answer builder.

Whenever all free LLM APIs are unconfigured, rate-limited (429), or down,
SeatLogic still returns accurate verified SQL data, simulation outputs,
knowledge graph relationships, and exact cited PDF excerpts.
"""

from __future__ import annotations

from typing import Any


def build_extractive_answer(
    question: str,
    sql_results: dict[str, Any] | None = None,
    graph_context: dict[str, Any] | None = None,
    simulation_output: dict[str, Any] | None = None,
    retrieved_docs: list[dict[str, Any]] | None = None,
) -> str:
    sections: list[str] = [
        "_Note: Live AI summarization is temporarily unavailable (free-tier quota/network). "
        "Below are the verified data records and official excerpts retrieved directly for your question._"
    ]

    if sql_results and sql_results.get("options"):
        opts = sql_results["options"][:10]
        yrs = sql_results.get("years_analyzed", [])
        lines = [f"### Historical Options (Years: {yrs})"]
        lines.append("| Institute | Program | Quota | Avg Closing | Chance |")
        lines.append("|---|---|---|---|---|")
        for o in opts:
            lines.append(
                f"| {o['institute']} | {o['academic_program']} | {o['quota']} | "
                f"{o['avg_closing_rank']} | {o['chance']} |"
            )
        sections.append("\n".join(lines))

    if sql_results and sql_results.get("history"):
        hist = sql_results["history"]
        lines = [
            f"### Historical Closing Rank Trend — {sql_results.get('institute', '')}",
            f"- **Program:** {sql_results.get('academic_program', '')}",
            f"- **Direction:** {sql_results.get('trend_direction', '')}",
            "",
            "| Year | Round | Opening | Closing |",
            "|---|---|---|---|",
        ]
        for h in hist:
            lines.append(
                f"| {h['year']} | {h['round']} | {h['opening_rank_raw']} | {h['closing_rank_raw']} |"
            )
        sections.append("\n".join(lines))

    if simulation_output:
        if "rounds" in simulation_output:
            lines = [f"### Round-wise Simulation ({simulation_output.get('year')}, Rank {simulation_output.get('rank')})"]
            for r in simulation_output["rounds"]:
                alloc = r.get("allocation")
                desc = f"{alloc['institute']} — {alloc['academic_program']}" if alloc else "No seat"
                lines.append(f"- **Round {r['round']} ({r['status']}):** {desc} (Closing: {r.get('closing_rank')})")
            sections.append("\n".join(lines))
        elif "outcome_changed" in simulation_output:
            sections.append(f"### What-If Comparison\n- {simulation_output.get('summary', '')}")
        elif "mistakes" in simulation_output:
            lines = [f"### Choice-Filling Inspection ({simulation_output.get('mistake_count', 0)} issue(s))"]
            for m in simulation_output["mistakes"]:
                lines.append(f"- **[{m['severity'].upper()}] {m['code']}:** {m['message']}")
            sections.append("\n".join(lines))

    if graph_context and graph_context.get("matched_institute"):
        lines = [
            f"### Institute Profile (Knowledge Graph): {graph_context['matched_institute']}",
            f"- **Type:** {graph_context.get('institute_type')}",
            f"- **Valid Quotas:** {graph_context.get('quotas')}",
        ]
        if "reasons" in graph_context:
            lines.append(f"- **Eligible:** {graph_context.get('eligible')}")
            for r in graph_context["reasons"]:
                lines.append(f"  - {r}")
        sections.append("\n".join(lines))

    if retrieved_docs:
        lines = ["### Relevant Official PDF Excerpts"]
        for doc in retrieved_docs[:3]:
            m = doc.get("metadata", {})
            cite = f"[{m.get('doc_id', 'doc')}, p. {m.get('page_num', '?')}]"
            excerpt = doc.get("text", "").strip()
            if len(excerpt) > 650:
                excerpt = excerpt[:650].rsplit(" ", 1)[0] + "..."
            lines.append(f"**{cite}** (score `{doc.get('score', 0)}`)\n> {excerpt.replace(chr(10), ' ')}")
        sections.append("\n\n".join(lines))

    if len(sections) == 1:
        sections.append(
            f"No matching records or official excerpts were found for: _{question}_. "
            "Try specifying your rank, category, home state, institute name, or target year."
        )

    return "\n\n".join(sections)
