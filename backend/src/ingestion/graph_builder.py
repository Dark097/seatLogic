"""Builds a lightweight NetworkX Knowledge Graph and persists it as JSON.

Graph schema (intentionally compact & readable):
- Nodes:
    * inst:<name>         (type=institute, institute_type=IIT/NIT+/IIIT/GFTI)
    * prog:<name>         (type=program)
    * quota:<code>        (type=quota)
    * seat:<name>         (type=seat_type)
    * gender:<name>       (type=gender)
    * doc:<doc_id>        (type=rule_document, year, doc_type, source_url)
- Edges:
    * (institute) -[:OFFERS]-> (program)
    * (institute) -[:HAS_QUOTA]-> (quota)
    * (institute) -[:GOVERNED_BY]-> (rule_document)
    * (seat_type) -[:REQUIRES_POOL]-> (gender)
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import networkx as nx
from networkx.readwrite import json_graph

from src.config.settings import settings


def build_knowledge_graph(
    db_path: Path | None = None,
    pdf_manifest_path: Path | None = None,
    out_path: Path | None = None,
) -> dict[str, Any]:
    db_path = db_path or settings.sqlite_db_path
    pdf_manifest_path = pdf_manifest_path or (settings.raw_dir / "pdfs" / "pdf_manifest.json")
    out_path = out_path or settings.graph_json_path

    G = nx.DiGraph()

    conn = sqlite3.connect(db_path)
    try:
        # Institute -> Program & Institute -> Quota relationships (distinct across 2020-2026)
        rows = conn.execute(
            """
            SELECT DISTINCT institute, institute_type, academic_program, quota, seat_type, gender
            FROM or_cr
            """
        ).fetchall()
    finally:
        conn.close()

    for inst, inst_type, prog, quota, seat, gender in rows:
        i_id = f"inst:{inst}"
        p_id = f"prog:{prog}"
        q_id = f"quota:{quota}"
        s_id = f"seat:{seat}"
        g_id = f"gender:{gender}"

        if i_id not in G:
            G.add_node(i_id, node_type="institute", label=inst, institute_type=inst_type)
        if p_id not in G:
            G.add_node(p_id, node_type="program", label=prog)
        if q_id not in G:
            G.add_node(q_id, node_type="quota", label=quota)
        if s_id not in G:
            G.add_node(s_id, node_type="seat_type", label=seat)
        if g_id not in G:
            G.add_node(g_id, node_type="gender", label=gender)

        G.add_edge(i_id, p_id, relation="OFFERS")
        G.add_edge(i_id, q_id, relation="HAS_QUOTA")
        G.add_edge(s_id, g_id, relation="ELIGIBLE_POOL")

    # Link official rule/eligibility documents to applicable institute groups
    if pdf_manifest_path.exists():
        docs = json.loads(pdf_manifest_path.read_text(encoding="utf-8"))
        for d in docs:
            d_id = f"doc:{d['doc_id']}"
            G.add_node(
                d_id,
                node_type="rule_document",
                label=d["title"],
                year=int(d["year"]),
                doc_type=d["doc_type"],
                source_url=d["url"],
            )
            doc_id_lower = d["doc_id"].lower()
            for node, attrs in list(G.nodes(data=True)):
                if attrs.get("node_type") != "institute":
                    continue
                itype = attrs.get("institute_type", "")
                if "nit_plus" in doc_id_lower and itype in {"NIT+", "IIIT", "GFTI"}:
                    G.add_edge(node, d_id, relation="GOVERNED_BY")
                elif "preparatory" in doc_id_lower and itype == "IIT":
                    G.add_edge(node, d_id, relation="GOVERNED_BY")
                elif d["doc_type"] in {"business_rules", "eligibility_cutoff"}:
                    G.add_edge(node, d_id, relation="GOVERNED_BY")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = json_graph.node_link_data(G)
    out_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    return {
        "graph_path": str(out_path.relative_to(settings.artifacts_dir.parents[1])),
        "graph_size_mb": round(out_path.stat().st_size / (1024 * 1024), 2),
        "node_count": G.number_of_nodes(),
        "edge_count": G.number_of_edges(),
    }
