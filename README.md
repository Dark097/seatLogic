# SeatLogic

A **Hybrid GraphRAG platform** that reconstructs historical JoSAA admission decisions (2020–2026) and explains eligibility restrictions with verifiable PDF citations.

## Clean Project Structure

```text
seatLogic/
├── backend/                  # Python FastAPI + LangGraph + SQLite + ChromaDB + NetworkX
│   ├── api/                  # FastAPI routes, schemas, middleware, sessions
│   ├── src/                  # Core modules (config, ingestion, storage, domain, llm, agents, cli)
│   ├── data/
│   │   ├── raw/              # Original OR-CR CSV & official PDFs (gitignored)
│   │   ├── staging/          # Extracted JSON/Markdown inspection files (gitignored)
│   │   └── artifacts/        # Read-only josaa.sqlite, kg.json, chroma_db/, manifests
│   ├── tests/                # Pytest suite & RAM benchmark
│   ├── .env.example          # Environment variables template
│   ├── requirements.txt      # Local dev & offline ingestion dependencies
│   └── requirements-prod.txt # Slim cloud dependencies (no PyTorch / PDF libs / Pandas)
├── frontend/                 # React + Vite + Tailwind CSS + Framer Motion UI
├── .gitignore
├── plan.md
├── decision.md
├── progress.md
└── README.md
```

## Run Locally (2 Terminals)

**Terminal 1 — Backend (`http://127.0.0.1:8000`)**
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn api.main:app --workers 1 --port 8000 --reload
```

**Terminal 2 — Frontend (`http://localhost:5173` / `:5175`)**
```powershell
cd frontend
npm run dev
```

## Run Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
