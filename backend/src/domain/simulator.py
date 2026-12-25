"""Deterministic round-wise JoSAA admission simulator & what-if engine.

Models JoSAA's core upward-only upgrade rule:
- In Round 1, you get the highest-priority (lowest index) choice whose closing
  rank >= your rank.
- In later rounds, if you are already holding preference #k, you can ONLY be
  upgraded to preferences #1 .. #(k-1). You never drop to a lower choice.
"""

from __future__ import annotations

from typing import Any

from src.storage.sqlite_repo import SQLiteRepo


class AdmissionSimulator:
    def __init__(self, repo: SQLiteRepo | None = None) -> None:
        self.repo = repo or SQLiteRepo()

    def simulate(
        self,
        rank: int,
        preferences: list[dict[str, str]],
        year: int = 2025,
        seat_type: str = "OPEN",
        gender: str = "Gender-Neutral",
    ) -> dict[str, Any]:
        """Simulate round-by-round seat allocation against historical cutoffs.

        Each preference dict expects:
          {"institute": ..., "academic_program": ..., "quota": ...}
        Optional per-choice overrides: `seat_type`, `gender`.
        """
        if not preferences:
            return {"year": year, "rank": rank, "rounds": [], "final_allocation": None}

        final_rounds = self.repo.get_final_round_by_year([year])
        max_round = final_rounds.get(year, 6)

        choice_cutoffs: list[dict[int, int]] = []
        for pref in preferences:
            cutoffs = self.repo.get_program_round_cutoffs(
                year=year,
                institute=pref["institute"],
                academic_program=pref["academic_program"],
                quota=pref["quota"],
                seat_type=pref.get("seat_type", seat_type),
                gender=pref.get("gender", gender),
            )
            choice_cutoffs.append(cutoffs)

        current_pref_idx: int | None = None
        round_trace: list[dict[str, Any]] = []

        for rnd in range(1, max_round + 1):
            search_limit = current_pref_idx if current_pref_idx is not None else len(preferences)
            upgraded = False
            for idx in range(search_limit):
                cr = choice_cutoffs[idx].get(rnd)
                if cr is not None and rank <= cr:
                    current_pref_idx = idx
                    upgraded = True
                    break

            if current_pref_idx is None:
                round_trace.append({
                    "round": rnd,
                    "status": "NO_SEAT",
                    "preference_no": None,
                    "allocation": None,
                    "closing_rank": None,
                })
            else:
                alloc = preferences[current_pref_idx]
                round_trace.append({
                    "round": rnd,
                    "status": "UPGRADED" if (upgraded and rnd > 1) else ("ALLOTTED" if upgraded else "RETAINED"),
                    "preference_no": current_pref_idx + 1,
                    "allocation": alloc,
                    "closing_rank": choice_cutoffs[current_pref_idx].get(rnd),
                })

        final_alloc = round_trace[-1] if round_trace else None
        return {
            "year": year,
            "rank": rank,
            "seat_type": seat_type,
            "gender": gender,
            "rounds": round_trace,
            "final_allocation": final_alloc if (final_alloc and final_alloc["status"] != "NO_SEAT") else None,
            "note": "Historical simulation based on published OR-CR cutoffs; not an official JoSAA allotment.",
        }

    def what_if_reorder(
        self,
        rank: int,
        original_preferences: list[dict[str, str]],
        new_preferences: list[dict[str, str]],
        year: int = 2025,
        seat_type: str = "OPEN",
        gender: str = "Gender-Neutral",
    ) -> dict[str, Any]:
        before = self.simulate(rank, original_preferences, year, seat_type, gender)
        after = self.simulate(rank, new_preferences, year, seat_type, gender)

        b_alloc = before["final_allocation"]
        a_alloc = after["final_allocation"]
        changed = (
            (b_alloc["allocation"] if b_alloc else None)
            != (a_alloc["allocation"] if a_alloc else None)
        )
        return {
            "year": year,
            "rank": rank,
            "outcome_changed": changed,
            "before": before["final_allocation"],
            "after": after["final_allocation"],
            "summary": (
                "Reordering changed your simulated final allocation."
                if changed
                else "Reordering did not change your simulated final allocation for this historical year."
            ),
        }
