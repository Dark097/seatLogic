"""Deterministic JoSAA choice-filling mistake detector (zero LLM)."""

from __future__ import annotations

from typing import Any

from src.storage.sqlite_repo import SQLiteRepo


class ChoiceMistakeDetector:
    def __init__(self, repo: SQLiteRepo | None = None) -> None:
        self.repo = repo or SQLiteRepo()

    def inspect(
        self,
        rank: int,
        preferences: list[dict[str, str]],
        year: int = 2025,
        seat_type: str = "OPEN",
        gender: str = "Gender-Neutral",
    ) -> dict[str, Any]:
        mistakes: list[dict[str, Any]] = []
        if not preferences:
            return {
                "mistake_count": 1,
                "mistakes": [{
                    "code": "EMPTY_LIST",
                    "severity": "high",
                    "message": "Your preference list is empty.",
                }],
            }

        seen: dict[tuple[str, str, str, str], int] = {}
        final_round = self.repo.get_final_round_by_year([year]).get(year, 6)
        closing_ranks: list[int | None] = []
        reachable_count = 0

        for idx, pref in enumerate(preferences, start=1):
            p_seat = pref.get("seat_type", seat_type)
            p_gender = pref.get("gender", gender)
            key = (
                pref["institute"].strip().lower(),
                pref["academic_program"].strip().lower(),
                pref["quota"].strip().upper(),
                p_gender.strip(),
            )

            # 1. Duplicate choice check
            if key in seen:
                mistakes.append({
                    "code": "DUPLICATE_CHOICE",
                    "severity": "medium",
                    "preference_no": idx,
                    "message": f"Choice #{idx} duplicates Choice #{seen[key]} ({pref['institute']} - {pref['academic_program']}).",
                })
            else:
                seen[key] = idx

            # 2. Gender pool mismatch
            if gender == "Gender-Neutral" and p_gender == "Female-Only":
                mistakes.append({
                    "code": "INELIGIBLE_GENDER_POOL",
                    "severity": "high",
                    "preference_no": idx,
                    "message": f"Choice #{idx} uses Female-Only pool, which is ineligible for a Gender-Neutral/male candidate.",
                })

            cutoffs = self.repo.get_program_round_cutoffs(
                year=year,
                institute=pref["institute"],
                academic_program=pref["academic_program"],
                quota=pref["quota"],
                seat_type=p_seat,
                gender=p_gender,
            )
            cr = cutoffs.get(final_round)
            closing_ranks.append(cr)
            if cr is not None and rank <= int(cr * 1.05):
                reachable_count += 1

        # 3. Order inversion: much easier/safe choice placed above a much harder dream choice
        for i in range(len(preferences)):
            cr_i = closing_ranks[i]
            if cr_i is None:
                continue
            for j in range(i + 1, len(preferences)):
                cr_j = closing_ranks[j]
                if cr_j is None:
                    continue
                if cr_i > cr_j * 1.35 and rank <= cr_i:
                    mistakes.append({
                        "code": "SAFE_ABOVE_DREAM",
                        "severity": "high",
                        "preference_no": i + 1,
                        "message": (
                            f"Choice #{i + 1} (closing rank {cr_i}) is significantly easier to get than "
                            f"Choice #{j + 1} (closing rank {cr_j}). Because JoSAA only upgrades upward, "
                            f"allotting #{i + 1} can lock you out of #{j + 1} unless you truly prefer #{i + 1}."
                        ),
                    })
                    break

        # 4. No realistic backup check
        if reachable_count == 0:
            mistakes.append({
                "code": "NO_SAFE_BACKUP",
                "severity": "high",
                "preference_no": None,
                "message": f"None of your choices had a {year} final-round closing rank within +5% of your rank ({rank}). Consider adding safer backups.",
            })

        return {
            "year": year,
            "rank": rank,
            "total_choices": len(preferences),
            "reachable_choices": reachable_count,
            "mistake_count": len(mistakes),
            "mistakes": mistakes,
        }
