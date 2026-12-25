"""Strict Pydantic request/response schemas for SeatLogic FastAPI endpoints."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PreferenceItem(BaseModel):
    institute: str = Field(..., min_length=2, max_length=200)
    academic_program: str = Field(..., min_length=2, max_length=250)
    quota: str = Field(..., min_length=2, max_length=10)
    seat_type: str | None = None
    gender: str | None = None


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=4, max_length=128)
    message: str = Field(..., min_length=1, max_length=1500)
    user_profile: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    session_id: str
    intent: str
    answer: str
    citations: list[dict[str, Any]]
    provider_used: str
    model_used: str
    degraded_mode: bool
    cache_hit: bool
    user_profile: dict[str, Any]


class RankOptionsRequest(BaseModel):
    rank: int = Field(..., ge=1, le=2_000_000)
    seat_type: str = "OPEN"
    gender: str = "Gender-Neutral"
    quotas: list[str] | None = None
    lookback_years: int = Field(default=3, ge=1, le=7)
    institute_type: str | None = None
    rank_exam: str | None = None  # "JEE_MAIN" | "JEE_ADVANCED"
    include_arch_plan: bool = False
    limit: int = Field(default=30, ge=1, le=100)


class SimulateRequest(BaseModel):
    rank: int = Field(..., ge=1, le=2_000_000)
    preferences: list[PreferenceItem] = Field(..., min_length=1, max_length=100)
    year: int = Field(default=2025, ge=2020, le=2026)
    seat_type: str = "OPEN"
    gender: str = "Gender-Neutral"


class WhatIfRequest(BaseModel):
    rank: int = Field(..., ge=1, le=2_000_000)
    original_preferences: list[PreferenceItem] = Field(..., min_length=1, max_length=100)
    new_preferences: list[PreferenceItem] = Field(..., min_length=1, max_length=100)
    year: int = Field(default=2025, ge=2020, le=2026)
    seat_type: str = "OPEN"
    gender: str = "Gender-Neutral"
