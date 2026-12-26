"""SeatLogic FastAPI application entrypoint.

Run locally with:
    uvicorn api.main:app --workers 1 --port 8000
"""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.middleware import SimpleRateLimiter, make_rate_limit_middleware
from api.routes import analysis, chat, health, simulation
from src.config.settings import settings

logger = logging.getLogger(__name__)

app = FastAPI(
    title="SeatLogic API",
    version="0.7.0",
    description="Historical JoSAA GraphRAG Advisor (Hybrid SQLite + NetworkX + ChromaDB).",
)

origins = [o.strip() for o in settings.cors_allowed_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.middleware("http")(make_rate_limit_middleware(SimpleRateLimiter(max_requests=30, window_seconds=60)))


@app.exception_handler(Exception)
async def safe_exception_handler(request: Request, exc: Exception):
    ref_id = str(uuid.uuid4())[:8]
    logger.exception("Unhandled error ref=%s path=%s", ref_id, request.url.path)
    headers = {}
    req_origin = request.headers.get("origin")
    if req_origin and (req_origin in origins or "*" in origins):
        headers["Access-Control-Allow-Origin"] = req_origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Something went wrong while processing your request. Please try again.",
            "reference_id": ref_id,
        },
        headers=headers,
    )


app.include_router(health.router)
app.include_router(chat.router)
app.include_router(analysis.router)
app.include_router(simulation.router)
