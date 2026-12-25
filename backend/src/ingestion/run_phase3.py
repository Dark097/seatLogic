"""Run Phase 3 end-to-end: chunking, ChromaDB indexing, KG build, and retrieval check."""

from __future__ import annotations

import json
import time

import psutil

from src.ingestion.chunker import build_chunks_from_staging
from src.ingestion.graph_builder import build_knowledge_graph
from src.storage.graph_store import GraphStore
from src.storage.vector_store import VectorStore


TEST_QUERIES = [
    ("What is the difference between Freeze, Float, and Slide?", 2026),
    ("What are the Class 12 top 20 percentile eligibility marks?", 2026),
    ("Which special eligibility restrictions apply to NIT+ institutions?", 2025),
    ("What preparatory courses are offered for IITs?", 2025),
]


def main() -> None:
    proc = psutil.Process()

    print("1. Chunking staged PDFs...")
    chunks = build_chunks_from_staging()
    prose_n = sum(1 for c in chunks if c["metadata"]["chunk_type"] == "prose")
    table_n = sum(1 for c in chunks if c["metadata"]["chunk_type"] == "table")
    print(f"   Total chunks: {len(chunks)} (prose={prose_n}, table={table_n})")

    print("2. Building persistent ChromaDB index with FastEmbed BAAI/bge-small-en-v1.5...")
    t0 = time.perf_counter()
    vs = VectorStore()
    embed_cfg = vs.rebuild_index(chunks)
    idx_secs = round(time.perf_counter() - t0, 2)
    print(f"   Indexed in {idx_secs}s | dim={embed_cfg['dimension']} | norm={embed_cfg['sample_l2_norm']}")

    print("3. Building NetworkX Knowledge Graph...")
    kg_info = build_knowledge_graph()
    print(f"   {json.dumps(kg_info)}")

    print("4. Testing retrieval latency & quality...")
    for query, yr in TEST_QUERIES:
        tq = time.perf_counter()
        hits = vs.search(query, top_k=3, year=yr)
        ms = round((time.perf_counter() - tq) * 1000, 1)
        top = hits[0] if hits else None
        if top:
            m = top["metadata"]
            print(
                f"   [{yr} | {ms}ms | score={top['score']}] "
                f"{m['doc_id']} p.{m['page_num']} ({m['chunk_type']}): {query}"
            )
        else:
            print(f"   [{yr} | {ms}ms] NO HITS: {query}")

    print("5. Testing GraphStore traversal...")
    gs = GraphStore()
    ctx = gs.get_institute_context("Indian Institute of Technology Bombay")
    print(f"   IIT Bombay: type={ctx['institute_type']} quotas={ctx['quotas']} programs={ctx['program_count']} rules={len(ctx['rule_documents'])}")

    rss_mb = round(proc.memory_info().rss / (1024 * 1024), 1)
    print(f"\nProcess RSS after indexing + search: {rss_mb} MB")


if __name__ == "__main__":
    main()
