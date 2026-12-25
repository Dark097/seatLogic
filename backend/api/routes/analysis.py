"""Zero-LLM deterministic rank explorer & historical trend endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query

from api.dependencies import container
from api.schemas import RankOptionsRequest

router = APIRouter(prefix="/api/ranks", tags=["ranks"])


@router.post("/options")
def rank_options(req: RankOptionsRequest):
    return container.nodes.rank_analyzer.find_available_options(
        rank=req.rank,
        seat_type=req.seat_type,
        gender=req.gender,
        quotas=req.quotas,
        lookback_years=req.lookback_years,
        institute_type=req.institute_type,
        rank_exam=req.rank_exam,
        include_arch_plan=req.include_arch_plan,
        limit=req.limit,
    )


@router.get("/institutes")
def list_institutes(year: int | None = Query(default=None, ge=2020, le=2026)):
    return {"institutes": container.nodes.sqlite_repo.get_institutes(year=year)}


@router.get("/programs")
def list_programs(
    institute: str = Query(..., min_length=2),
    year: int | None = Query(default=None, ge=2020, le=2026),
):
    return container.nodes.sqlite_repo.get_programs_for_institute(institute=institute, year=year)


@router.get("/history")
def rank_history(
    institute: str = Query(..., min_length=2),
    program: str = Query(..., min_length=2),
    seat_type: str = Query(default="OPEN"),
    gender: str = Query(default="Gender-Neutral"),
    quota: str | None = Query(default=None),
):
    return container.nodes.rank_analyzer.analyze_trend(
        institute=institute,
        academic_program=program,
        seat_type=seat_type,
        gender=gender,
        quota=quota,
    )
