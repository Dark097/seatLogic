"""Zero-LLM deterministic simulation, mistake-checking, and what-if endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from api.dependencies import container
from api.schemas import SimulateRequest, WhatIfRequest

router = APIRouter(prefix="/api", tags=["simulation"])


@router.post("/simulate")
def simulate(req: SimulateRequest):
    prefs = [p.model_dump(exclude_none=True) for p in req.preferences]
    return container.nodes.simulator.simulate(
        rank=req.rank,
        preferences=prefs,
        year=req.year,
        seat_type=req.seat_type,
        gender=req.gender,
    )


@router.post("/check-choices")
def check_choices(req: SimulateRequest):
    prefs = [p.model_dump(exclude_none=True) for p in req.preferences]
    return container.nodes.mistake_detector.inspect(
        rank=req.rank,
        preferences=prefs,
        year=req.year,
        seat_type=req.seat_type,
        gender=req.gender,
    )


@router.post("/what-if")
def what_if(req: WhatIfRequest):
    orig = [p.model_dump(exclude_none=True) for p in req.original_preferences]
    new = [p.model_dump(exclude_none=True) for p in req.new_preferences]
    return container.nodes.simulator.what_if_reorder(
        rank=req.rank,
        original_preferences=orig,
        new_preferences=new,
        year=req.year,
        seat_type=req.seat_type,
        gender=req.gender,
    )
