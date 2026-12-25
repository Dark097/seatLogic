"""Historical opening/closing rank analyzer (pure Python + SQLite, zero LLM)."""

from __future__ import annotations

from typing import Any

from src.storage.sqlite_repo import SQLiteRepo


def _classify_chance(rank: int, avg_closing: int) -> str:
    if rank <= avg_closing * 0.85:
        return "Safe"
    if rank <= avg_closing * 1.05:
        return "Target"
    return "Ambitious"


class RankAnalyzer:
    def __init__(self, repo: SQLiteRepo | None = None) -> None:
        self.repo = repo or SQLiteRepo()

    def find_available_options(
        self,
        rank: int,
        seat_type: str = "OPEN",
        gender: str = "Gender-Neutral",
        quotas: list[str] | None = None,
        lookback_years: int = 3,
        institute_type: str | None = None,
        rank_exam: str | None = None,
        include_arch_plan: bool = False,
        limit: int = 30,
    ) -> dict[str, Any]:
        all_years = self.repo.get_available_years()
        selected_years = all_years[-lookback_years:] if lookback_years else all_years

        exclude_types: list[str] | None = None
        if rank_exam == "JEE_ADVANCED":
            institute_type = "IIT"
        elif rank_exam == "JEE_MAIN" and not institute_type:
            exclude_types = ["IIT"]

        rows = self.repo.find_options_by_rank(
            rank=rank,
            seat_type=seat_type,
            gender=gender,
            quotas=quotas,
            years=selected_years,
            institute_type=institute_type,
            exclude_institute_types=exclude_types,
            exclude_arch_plan=(rank_exam == "JEE_MAIN" and not include_arch_plan),
            limit=limit,
        )

        buckets = {"Safe": [], "Target": [], "Ambitious": []}
        for r in rows:
            avg_cr = int(r["avg_closing_rank"])
            label = _classify_chance(rank, avg_cr)
            enriched = {**r, "chance": label}
            buckets[label].append(enriched)

        return {
            "rank": rank,
            "seat_type": seat_type,
            "gender": gender,
            "years_analyzed": selected_years,
            "total_matches": len(rows),
            "buckets": buckets,
            "options": [{**r, "chance": _classify_chance(rank, int(r["avg_closing_rank"]))} for r in rows],
        }

    def analyze_trend(
        self,
        institute: str,
        academic_program: str,
        seat_type: str = "OPEN",
        gender: str = "Gender-Neutral",
        quota: str | None = None,
    ) -> dict[str, Any]:
        history = self.repo.get_cutoff_history(
            institute=institute,
            academic_program=academic_program,
            seat_type=seat_type,
            gender=gender,
            quota=quota,
            final_round_only=True,
        )
        if not history:
            return {"found": False, "history": [], "summary": "No matching historical cutoffs found."}

        closing_vals = [int(r["closing_rank"]) for r in history if r["closing_rank"] is not None]
        first_cr, last_cr = closing_vals[0], closing_vals[-1]
        direction = (
            "more competitive (closing rank got stricter)"
            if last_cr < first_cr
            else "less competitive (closing rank relaxed)"
            if last_cr > first_cr
            else "stable"
        )
        return {
            "found": True,
            "institute": history[-1]["institute"],
            "academic_program": history[-1]["academic_program"],
            "quota": history[-1]["quota"],
            "seat_type": seat_type,
            "gender": gender,
            "years_covered": [int(r["year"]) for r in history],
            "trend_direction": direction,
            "min_closing_rank": min(closing_vals),
            "max_closing_rank": max(closing_vals),
            "latest_closing_rank": last_cr,
            "history": history,
        }
