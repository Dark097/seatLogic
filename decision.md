# SeatLogic — Architectural Decision Log

Every major technical choice made for SeatLogic, with its rationale and trade-offs.

| # | Area | Decision | Reason / Verified Evidence | Trade-off |
|---|---|---|---|---|
| 1 | **Budget** | Strict ₹0 across dev, hosting, APIs, DBs | Project requirement; no paid trials or credit-card auto-upgrades | Finite daily LLM quotas; cold starts on free hosting |
| 2 | **OR-CR Data Source** | Hybrid: compiled open-source CSV (`Harith-Y/JoSAA-CSAB-Closing-Rank-Predictor`) + official spot-check | Saves scraping time; covers 2020–2026 cleanly (`426,253` rows, 0 nulls) | Repo has no explicit SPDX license (underlying public JoSAA data); 2026 has R1–R5 |
| 3 | **Rank Storage** | SQLite (`data/artifacts/josaa.sqlite`), NOT ChromaDB | Vector search is poor at numerical rank comparisons (`closing_rank >= N`) | Currently `152.82 MB`; normalize lookup tables before Phase 7 deployment |
| 4 | **PDF Scope** | Incremental: latest 2 years (2025–2026) first → expand to 7 years in Phase 6 | Faster pipeline validation before processing 7 years of rulebooks | Older year-specific rules arrive in Phase 6 |
| 5 | **PDF Extraction** | `PyMuPDF` (prose) + `PDFPlumber` (tables) → `data/staging/` inspection gate | Fast prose + accurate table structure preserving headers/page numbers | Slightly slower offline; never runs in cloud |
| 6 | **Embeddings** | **Option B:** `FastEmbed` `BAAI/bge-small-en-v1.5` (ONNX quantized, 384-dim) for both ingestion & query | Identical tokenizer, pooling, quantization & L2 norm across offline and cloud; avoids PyTorch | Must benchmark total RAM with FastAPI + LangGraph in Phase 7 |
| 7 | **Knowledge Graph** | NetworkX + JSON (`data/artifacts/kg.json`) behind `GraphStore` interface | Completely free, lightweight (`0.41 MB`), zero DB server required | In-memory; abstract interface allows Neo4j swap later |
| 8 | **Vector DB** | Local persistent ChromaDB (read-only bundle, optional `/tmp` writable copy) | No credit card, never pauses after 1 week of inactivity (unlike Qdrant/Supabase free) | Must verify runtime writability & `<400 MB` RAM in Phase 7 |
| 9 | **LLM Fallback Chain** | Gemini Free → Groq Free → OpenRouter `:free` → **Zero-LLM Extractive Fallback** | Provider-independent; avoids single-provider quota outages | Free model IDs may rotate; kept configurable in `.env` |
| 10 | **Mistral API** | **Removed** from fallback chain | Official docs confirm Mistral Free mode includes no API usage (`HTTP 402`) | None |
| 11 | **Backend Hosting** | Render Free (`512 MB` RAM, 1 worker) — *pending Phase 7 RAM benchmark* | Zero credit card, Git-based deploy, 750 free hrs/mo | Sleeps after 15 min idle (~30–60s cold start); ephemeral disk |
| 12 | **Hugging Face Spaces** | **Removed** as FastAPI host option | New personal Docker/Gradio CPU Basic spaces require paid PRO plan | None |
| 13 | **Frontend Hosting** | Vercel Hobby (React + Vite + Tailwind) | 100 GB bandwidth/mo, no cold starts, no credit card | Personal / non-commercial use only |
| 14 | **Conversation State** | `MemorySaver` (TTL-bounded) + browser `localStorage` backup | ₹0, zero extra DB dependencies; survives Render sleep per browser | Does not sync chat history across different devices |
| 15 | **Dependency Split** | `requirements.txt` (offline dev/ingest) vs `requirements-prod.txt` (slim cloud) | Keeps cloud image small & fast; avoids PyTorch/PDF libs in prod | Two files to keep aligned |
| 16 | **Execution Gate** | One phase at a time; wait for explicit `start phase [number]` | Human-in-the-loop control over every major step | Slightly slower pace, zero surprises |
