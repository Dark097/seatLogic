"""Read-only parameterized SQLite repository for `data/artifacts/josaa.sqlite`.

Using parameterized SQL queries keeps memory usage tiny (no Pandas DataFrames
loaded into cloud RAM) and prevents SQL injection.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from src.config.settings import settings


class SQLiteRepo:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or settings.sqlite_db_path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        resolved = self.db_path.resolve().as_posix()
        try:
            conn = sqlite3.connect(f"file:{resolved}?mode=ro&immutable=1", uri=True)
        except sqlite3.OperationalError:
            conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def get_available_years(self) -> list[int]:
        with self._connect() as conn:
            rows = conn.execute("SELECT DISTINCT year FROM or_cr ORDER BY year").fetchall()
        return [int(r[0]) for r in rows]

    def get_final_round_by_year(self, years: list[int]) -> dict[int, int]:
        if not years:
            return {}
        placeholders = ",".join("?" for _ in years)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT year, MAX(round) AS max_r FROM or_cr WHERE year IN ({placeholders}) GROUP BY year",
                years,
            ).fetchall()
        return {int(r["year"]): int(r["max_r"]) for r in rows}

    def find_options_by_rank(
        self,
        rank: int,
        seat_type: str = "OPEN",
        gender: str = "Gender-Neutral",
        quotas: list[str] | None = None,
        years: list[int] | None = None,
        institute_type: str | None = None,
        exclude_institute_types: list[str] | None = None,
        exclude_arch_plan: bool = False,
        include_preparatory: bool = False,
        tolerance_ratio: float = 0.20,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Find programs whose final-round closing rank is near or above `rank`."""
        all_years = years or self.get_available_years()[-3:]
        final_rounds = self.get_final_round_by_year(all_years)
        if not final_rounds:
            return []

        lower_bound = int(rank * (1.0 - tolerance_ratio))
        yr_round_clause = " OR ".join("(year = ? AND round = ?)" for _ in final_rounds)
        params: list[Any] = []
        for y, r in sorted(final_rounds.items()):
            params.extend([y, r])

        where = [
            f"({yr_round_clause})",
            "seat_type = ?",
            "gender = ?",
            "closing_rank IS NOT NULL",
            "closing_rank >= ?",
        ]
        params.extend([seat_type, gender, lower_bound])

        if not include_preparatory:
            where.append("is_preparatory = 0")
        if quotas:
            q_ph = ",".join("?" for _ in quotas)
            where.append(f"quota IN ({q_ph})")
            params.extend(quotas)
        if institute_type:
            where.append("institute_type = ?")
            params.append(institute_type)
        if exclude_institute_types:
            ex_ph = ",".join("?" for _ in exclude_institute_types)
            where.append(f"institute_type NOT IN ({ex_ph})")
            params.extend(exclude_institute_types)
        if exclude_arch_plan:
            where.append(
                "(LOWER(academic_program) NOT LIKE '%architecture%' "
                "AND LOWER(academic_program) NOT LIKE '%planning%')"
            )

        sql = f"""
            SELECT
                institute,
                institute_type,
                academic_program,
                quota,
                seat_type,
                gender,
                COUNT(DISTINCT year) AS years_available,
                MIN(closing_rank) AS best_closing_rank,
                MAX(closing_rank) AS worst_closing_rank,
                CAST(ROUND(AVG(closing_rank)) AS INTEGER) AS avg_closing_rank,
                MIN(year) AS min_year,
                MAX(year) AS max_year
            FROM or_cr
            WHERE {' AND '.join(where)}
            GROUP BY institute, institute_type, academic_program, quota, seat_type, gender
            ORDER BY ABS(AVG(closing_rank) - ?) ASC
            LIMIT ?
        """
        params.extend([rank, limit])

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_cutoff_history(
        self,
        institute: str,
        academic_program: str,
        seat_type: str = "OPEN",
        gender: str = "Gender-Neutral",
        quota: str | None = None,
        final_round_only: bool = True,
    ) -> list[dict[str, Any]]:
        where = [
            "LOWER(institute) LIKE ?",
            "LOWER(academic_program) LIKE ?",
            "seat_type = ?",
            "gender = ?",
            "is_preparatory = 0",
        ]
        params: list[Any] = [f"%{institute.lower()}%", f"%{academic_program.lower()}%", seat_type, gender]
        if quota:
            where.append("quota = ?")
            params.append(quota)

        sql = f"""
            SELECT year, round, institute, academic_program, quota, seat_type, gender,
                   opening_rank, closing_rank, opening_rank_raw, closing_rank_raw
            FROM or_cr
            WHERE {' AND '.join(where)}
            ORDER BY year, round
        """
        with self._connect() as conn:
            rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        if not final_round_only or not rows:
            return rows

        max_by_year: dict[int, int] = {}
        for r in rows:
            y = int(r["year"])
            max_by_year[y] = max(max_by_year.get(y, 0), int(r["round"]))
        return [r for r in rows if int(r["round"]) == max_by_year[int(r["year"])]]

    def get_institutes(self, year: int | None = None) -> list[dict[str, str]]:
        """Return distinct institutes & types sorted alphabetically for UI pickers."""
        if year is not None:
            sql = """
                SELECT DISTINCT institute, institute_type
                FROM or_cr
                WHERE year = ?
                ORDER BY institute
            """
            params: tuple[Any, ...] = (year,)
        else:
            sql = """
                SELECT DISTINCT institute, institute_type
                FROM or_cr
                ORDER BY institute
            """
            params = ()
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [{"institute": r["institute"], "institute_type": r["institute_type"]} for r in rows]

    def get_programs_for_institute(
        self, institute: str, year: int | None = None
    ) -> dict[str, Any]:
        """Return exact academic programs & valid quotas for one institute."""
        if year is not None:
            p_sql = """
                SELECT DISTINCT academic_program FROM or_cr
                WHERE institute = ? AND year = ? AND is_preparatory = 0
                ORDER BY academic_program
            """
            q_sql = """
                SELECT DISTINCT quota FROM or_cr
                WHERE institute = ? AND year = ? AND is_preparatory = 0
                ORDER BY quota
            """
            params: tuple[Any, ...] = (institute, year)
        else:
            p_sql = """
                SELECT DISTINCT academic_program FROM or_cr
                WHERE institute = ? AND is_preparatory = 0
                ORDER BY academic_program
            """
            q_sql = """
                SELECT DISTINCT quota FROM or_cr
                WHERE institute = ? AND is_preparatory = 0
                ORDER BY quota
            """
            params = (institute,)
        with self._connect() as conn:
            programs = [r[0] for r in conn.execute(p_sql, params).fetchall()]
            quotas = [r[0] for r in conn.execute(q_sql, params).fetchall()]
        return {"institute": institute, "programs": programs, "quotas": quotas}

    def get_program_round_cutoffs(
        self,
        year: int,
        institute: str,
        academic_program: str,
        quota: str,
        seat_type: str,
        gender: str,
    ) -> dict[int, int]:
        """Return {round_num: closing_rank} for one specific choice in a given year."""
        sql = """
            SELECT round, closing_rank
            FROM or_cr
            WHERE year = ?
              AND LOWER(institute) = LOWER(?)
              AND LOWER(academic_program) = LOWER(?)
              AND quota = ?
              AND seat_type = ?
              AND gender = ?
              AND is_preparatory = 0
              AND closing_rank IS NOT NULL
            ORDER BY round
        """
        with self._connect() as conn:
            rows = conn.execute(
                sql, (year, institute, academic_program, quota, seat_type, gender)
            ).fetchall()
        return {int(r["round"]): int(r["closing_rank"]) for r in rows}
