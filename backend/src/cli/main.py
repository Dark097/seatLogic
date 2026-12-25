"""Interactive terminal CLI for SeatLogic (Phase 5).

Run with:
    python -m src.cli.main
"""

from __future__ import annotations

import uuid

from src.agents.nodes import SeatLogicNodes
from src.agents.workflow import build_workflow


def main() -> None:
    print("=" * 64)
    print("  SeatLogic CLI — Historical JoSAA GraphRAG Advisor")
    print("  Type 'exit' to quit, 'status' to check LLM provider health.")
    print("=" * 64)

    nodes = SeatLogicNodes()
    app = build_workflow(nodes=nodes)
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    while True:
        try:
            query = input("\nYou > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not query:
            continue
        if query.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break
        if query.lower() == "status":
            print("Provider health:", nodes.llm_router.get_health())
            print("Cache entries:", len(nodes.cache))
            continue

        result = app.invoke({"user_query": query, "session_id": thread_id}, config=config)
        tag = f"[{result.get('provider_used')}]"
        if result.get("cache_hit"):
            tag += " [CACHE HIT]"
        if result.get("degraded_mode"):
            tag += " [EXTRACTIVE FALLBACK]"

        print(f"\nSeatLogic {tag}\n")
        print(result.get("final_answer", ""))

        citations = result.get("citations") or []
        if citations:
            print("\nSources:")
            for c in citations[:3]:
                print(f"  - [{c['doc_id']}, p. {c['page_num']}] {c['title']} ({c['source_url']})")


if __name__ == "__main__":
    main()
