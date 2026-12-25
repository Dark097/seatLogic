"""Central configuration loader for SeatLogic.

Reads environment variables from `.env` (if present) and exposes a single
typed `Settings` instance so other modules never hardcode paths or model names.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Project root: .../seatLogic/
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _resolve_path(env_key: str, default_relative: str) -> Path:
    raw = os.getenv(env_key, default_relative).strip()
    path = Path(raw)
    return path if path.is_absolute() else (BASE_DIR / path)


@dataclass(frozen=True)
class Settings:
    # Environment
    app_env: str = os.getenv("APP_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    # Free LLM providers (never log or expose keys)
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    openrouter_model: str = os.getenv("OPENROUTER_MODEL", "openrouter/free")

    llm_timeout_seconds: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "25"))
    llm_max_retries: int = int(os.getenv("LLM_MAX_RETRIES", "1"))
    llm_circuit_breaker_seconds: int = int(os.getenv("LLM_CIRCUIT_BREAKER_SECONDS", "60"))

    # Embeddings (Option B default: FastEmbed)
    embedding_provider: str = os.getenv("EMBEDDING_PROVIDER", "fastembed")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    embedding_dim: int = int(os.getenv("EMBEDDING_DIM", "384"))

    # Data & artifact paths
    raw_dir: Path = BASE_DIR / "data" / "raw"
    staging_dir: Path = BASE_DIR / "data" / "staging"
    artifacts_dir: Path = BASE_DIR / "data" / "artifacts"

    sqlite_db_path: Path = _resolve_path("SQLITE_DB_PATH", "data/artifacts/josaa.sqlite")
    graph_json_path: Path = _resolve_path("GRAPH_JSON_PATH", "data/artifacts/kg.json")
    chroma_db_path: Path = _resolve_path("CHROMA_DB_PATH", "data/artifacts/chroma_db")
    chroma_collection_name: str = os.getenv("CHROMA_COLLECTION_NAME", "josaa_rules")
    chroma_working_dir: str = os.getenv("CHROMA_WORKING_DIR", "").strip()

    # Memory, cache & session limits
    max_history_turns: int = int(os.getenv("MAX_HISTORY_TURNS", "6"))
    max_active_sessions: int = int(os.getenv("MAX_ACTIVE_SESSIONS", "100"))
    session_ttl_minutes: int = int(os.getenv("SESSION_TTL_MINUTES", "30"))
    max_cache_entries: int = int(os.getenv("MAX_CACHE_ENTRIES", "200"))
    semantic_cache_threshold: float = float(os.getenv("SEMANTIC_CACHE_THRESHOLD", "0.94"))

    # CORS
    cors_allowed_origins: str = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173")


settings = Settings()
