# SeatLogic — Architecture & Implementation Plan (v2)

A **₹0-budget Hybrid GraphRAG platform** that reconstructs historical JoSAA admission decisions (2020–2026) and explains eligibility restrictions with verifiable PDF citations.

## 1. Two-Pipeline Architecture

- **Pipeline A — Offline Ingestion (Local Windows PC):**
  Collect & verify OR-CR CSVs → extract official PDFs (`PyMuPDF` + `PDFPlumber`) → human staging inspection → chunk & embed (`FastEmbed BAAI/bge-small-en-v1.5`) → build `josaa.sqlite`, `kg.json`, `chroma_db/`, `embedding_config.json`, `source_manifest.json`.
- **Pipeline B — Cloud Inference (Render Free + Vercel Hobby):**
  Load pre-built read-only artifacts (copy `chroma_db/` to writable `/tmp` on startup if required) → FastAPI (`1 worker`, **target `<400 MB` peak RSS**) → LangGraph + bounded `MemorySaver` → deterministic Python engines + SQLite + NetworkX + ChromaDB → LLM Fallback Router → React + Tailwind frontend.

> **Hard rule:** PyTorch, `sentence-transformers`, `PyMuPDF`, `PDFPlumber`, and `pandas` are **excluded** from `requirements-prod.txt`.

## 2. LLM Fallback Chain

1. **Gemini API (Free Tier)** — primary
2. **Groq (Free Tier)** — secondary
3. **OpenRouter (`:free` models)** — tertiary
4. **Zero-LLM Extractive Fallback** — always available (returns verified SQL tables, graph paths, simulation results, and cited PDF excerpts)

Controls: provider-independent interface, strict timeouts, bounded retries, short circuit-breaker cooldown on `429`/`5xx`, zero raw errors exposed to users.

## 3. Memory & Embedding Constraints

- **Target peak RSS:** `< 400 MB` on Render Free (`512 MB` hard limit), benchmarked in Phase 7 with full 7-year data + concurrency.
- **Embedding rule:** Never query a BGE vector index with a different model family (e.g., Gemini embeddings).
- **Contingency (if `>400 MB`):** Discuss alternatives with user before changing any tech (`sqlite-vec` / NumPy float16 vector scan inside SQLite, slimmer `langchain-core` usage, Railway Free evaluation).

## 4. Phase-Wise Roadmap

| Phase | Scope | Verification Gate | Status |
|---|---|---|---|
| **Phase 0** | Folder skeleton, `.gitignore`, `.env.example`, split `requirements`, Python 3.13 `.venv` | Clean imports, zero secrets | **Done** |
| **Phase 1** | Hybrid OR-CR CSV (2020–2026), manifest, anomaly audit, indexed `josaa.sqlite` | Audit report & spot-check sample | **Done** |
| **Phase 2** | Latest 2 years official PDFs (2025–2026), `PyMuPDF` + `PDFPlumber` → `data/staging/` | Manual preview inspection | **Done** |
| **Phase 3** | Chunker + FastEmbed `BAAI/bge-small-en-v1.5` + ChromaDB + NetworkX `kg.json` | Retrieval quality, latency & config | **Done** |
| **Phase 4** | Pure Python `domain/` engines (ranks, simulator, mistakes, eligibility) | Pytest on real JoSAA data | **Done** |
| **Phase 5** | LLM Fallback Router + Cache + LangGraph + `MemorySaver` + Terminal CLI | Sample questions + simulated `429` | **Done** |
| **Phase 6** | Expand PDFs from 2 years → all available years (2021–2026) | Year-filtered citation integrity | **Done** |
| **Phase 7** | FastAPI backend + ChromaDB writability check + **`<400 MB` RAM benchmark** | Benchmark pass (**`343.6 MB`**) | **Done** |
| **Phase 8** | React + Tailwind frontend + Vercel + Render Free deployment | End-to-end test with PC switched off | Pending |

### Optional Future Improvements
- External persistent conversation DB (Turso Free / Supabase Free) for cross-device history
- Normalized SQLite lookup tables (`institutes`, `programs`) to shrink `josaa.sqlite` ~3–4×
- Neo4j migration (behind `src/storage/graph_store.py`) if graph complexity ever requires it
- Seat Matrix integration for capacity-aware simulation
