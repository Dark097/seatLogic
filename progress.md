# SeatLogic — Project Progress

**Last Updated:** 2026-12-26  
**Current Status:** All phases implemented! Option 3 UI finalized, repo organized into `backend/` + `frontend/`, and deployment files (`backend/Dockerfile`, `backend/.dockerignore`, `render.yaml`, `frontend/vercel.json`) created. Ready to push to GitHub and deploy to Render Free + Vercel Hobby.

## Summary

| Phase | Name | Status | Key Artifact / Verification |
|---|---|---|---|
| **0** | Project Setup & Environment | Completed | Modular folders, `.venv` (Python 3.13), `.env.example`, `.gitignore`, split `requirements`, `src/config/settings.py` |
| **1** | OR-CR Data & SQLite (2020–2026) | Completed | `data/artifacts/josaa.sqlite` (**426,253 rows**, 152.82 MB, 0 nulls, 8,097 prep rows), `source_manifest.json`, `phase1_audit_report.md` |
| **2** | Official PDF Extraction (2025–2026) | Completed | 5 official PDFs, **240 pages, 92 tables, 0 empty pages** staged in `data/staging/pdfs/` + `phase2_inspection_report.md` |
| **3** | Vector Store & Knowledge Graph | Completed | `chroma_db/` (**562 chunks**: 445 prose, 117 table), `embedding_config.json` (384-dim, norm=1.0), `kg.json` (0.41 MB, 522 nodes, 1,988 edges), 4/4 retrieval tests passed |
| **4** | Pure Python Domain Engines | Completed | `sqlite_repo.py`, `rank_analyzer.py`, `simulator.py`, `mistake_detector.py`, `eligibility.py` — `pytest tests/test_domain.py`: **5/5 passed (1.99s)** |
| **5** | LLM Router, Cache, LangGraph & CLI | Completed | `prompts.py`, `providers.py`, `extractive_fallback.py`, `router.py`, `cache_store.py`, `agents/` (state, classifier, nodes, workflow + `MemorySaver`), `cli/main.py` — `pytest tests/test_phase5.py`: **5/5 passed (5.20s)** |
| **6** | Expand PDFs to All Available Years | Completed | **19 official PDFs (2021–2026)**, **1,471 chunks** (1,178 prose, 293 table), `kg.json` (0.58 MB, 536 nodes, 3,219 edges), **6/6 year-isolation passed** *(2020 PDF not hosted on JoSAA archive)* |
| **7** | FastAPI + `<400 MB` RAM Benchmark | Completed | `api/` (schemas, sessions, middleware, dependencies, 4 routers, `main.py`) — `pytest tests/test_api.py`: **4/4 passed** | **Peak RSS: `343.6 MB` (`PASS <400 MB` with 5 concurrent chats!)** |
| **8** | React + Tailwind UI & Cloud Deploy | In Progress (Frontend Done) | `frontend/` React 19 + Vite + Tailwind v4 + Framer Motion — `npm run build` passed (`4.97s`); awaiting user local review before cloud deploy configs |

## Key Verified Metrics So Far

- **OR-CR Coverage:** `2020–2026` (2020–2023 & 2025: R1–R6; 2024 & 2026: R1–R5)
- **Institutes:** 23 IITs, 32 NIT+, 30 IIITs, 62 GFTIs
- **Retrieval Latency (Phase 3):** `9.4 ms – 43.9 ms` per query (cosine scores `0.6963 – 0.7854`)
- **Early Memory Watchpoint:** `423.4 MB` RSS measured right after batch indexing + search in one process; query-only RSS will be formally benchmarked in Phase 7 against the `<400 MB` Render Free target.
- **SQLite Size Watchpoint:** `152.82 MB` unnormalized — candidate to compact via lookup tables before Phase 7 deployment.

## Next Step

User runs backend + frontend locally to review UI & UX. Once approved, create deployment configs (`Dockerfile`, `render.yaml`, `frontend/vercel.json`) and deploy to Vercel Hobby + Render Free.
