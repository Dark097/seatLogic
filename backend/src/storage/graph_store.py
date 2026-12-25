"""Read-only abstracted wrapper around the NetworkX Knowledge Graph (`kg.json`).

Keeping all graph traversal here lets us swap NetworkX -> Neo4j later without
changing any agent or API code.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import networkx as nx
from networkx.readwrite import json_graph

from src.config.settings import settings


class GraphStore:
    def __init__(self, graph_path: Path | None = None) -> None:
        self.graph_path = graph_path or settings.graph_json_path
        self._graph: nx.DiGraph | None = None

    @property
    def graph(self) -> nx.DiGraph:
        if self._graph is None:
            data = json.loads(self.graph_path.read_text(encoding="utf-8"))
            self._graph = json_graph.node_link_graph(data)
        return self._graph

    def get_institute_context(self, institute_query: str) -> dict[str, Any]:
        q = institute_query.strip().lower()
        G = self.graph
        matched = [
            (n, attrs)
            for n, attrs in G.nodes(data=True)
            if attrs.get("node_type") == "institute" and q in attrs.get("label", "").lower()
        ]
        if not matched:
            return {"matched_institutes": [], "quotas": [], "rule_documents": [], "program_count": 0}

        inst_node, inst_attrs = matched[0]
        quotas = []
        rule_docs = []
        programs = []
        for _, target, edge in G.out_edges(inst_node, data=True):
            t_attrs = G.nodes[target]
            rel = edge.get("relation")
            if rel == "HAS_QUOTA":
                quotas.append(t_attrs["label"])
            elif rel == "GOVERNED_BY":
                rule_docs.append({
                    "title": t_attrs["label"],
                    "year": t_attrs.get("year"),
                    "doc_type": t_attrs.get("doc_type"),
                    "source_url": t_attrs.get("source_url"),
                })
            elif rel == "OFFERS":
                programs.append(t_attrs["label"])

        return {
            "matched_institute": inst_attrs["label"],
            "institute_type": inst_attrs.get("institute_type"),
            "quotas": sorted(set(quotas)),
            "program_count": len(programs),
            "sample_programs": sorted(programs)[:8],
            "rule_documents": rule_docs,
        }
