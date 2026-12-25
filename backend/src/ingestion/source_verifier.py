"""Audits `data/artifacts/josaa.sqlite` for completeness, anomalies, and spot-check sampling."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from src.config.settings import settings


def run_audit(db_path: Path | None = None, sample_size_per_year: int = 3) -> dict[str, Any]:
    db_path = db_path or settings.sqlite_db_path
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        total_rows = conn.execute("SELECT COUNT(*) FROM or_cr").fetchone()[0]

        by_year_round = [
            dict(r)
            for r in conn.execute(
                """
                SELECT year, round, COUNT(*) AS rows
                FROM or_cr
                GROUP BY year, round
                ORDER BY year, round
                """
            ).fetchall()
        ]

        by_inst_type = [
            dict(r)
            for r in conn.execute(
                """
                SELECT institute_type, COUNT(DISTINCT institute) AS institutes, COUNT(*) AS rows
                FROM or_cr
                GROUP BY institute_type
                ORDER BY rows DESC
                """
            ).fetchall()
        ]

        distinct_quotas = [r[0] for r in conn.execute("SELECT DISTINCT quota FROM or_cr ORDER BY quota")]
        distinct_seats = [r[0] for r in conn.execute("SELECT DISTINCT seat_type FROM or_cr ORDER BY seat_type")]
        distinct_genders = [r[0] for r in conn.execute("SELECT DISTINCT gender FROM or_cr ORDER BY gender")]

        anomalies = {
            "null_opening_rank": conn.execute("SELECT COUNT(*) FROM or_cr WHERE opening_rank IS NULL").fetchone()[0],
            "null_closing_rank": conn.execute("SELECT COUNT(*) FROM or_cr WHERE closing_rank IS NULL").fetchone()[0],
            "closing_less_than_opening": conn.execute(
                """
                SELECT COUNT(*) FROM or_cr
                WHERE opening_rank IS NOT NULL AND closing_rank IS NOT NULL
                  AND closing_rank < opening_rank
                """
            ).fetchone()[0],
            "preparatory_rows": conn.execute("SELECT COUNT(*) FROM or_cr WHERE is_preparatory = 1").fetchone()[0],
            "blank_institute": conn.execute("SELECT COUNT(*) FROM or_cr WHERE institute = ''").fetchone()[0],
            "blank_program": conn.execute("SELECT COUNT(*) FROM or_cr WHERE academic_program = ''").fetchone()[0],
        }

        years = [r[0] for r in conn.execute("SELECT DISTINCT year FROM or_cr ORDER BY year")]
        spot_samples: list[dict[str, Any]] = []
        for yr in years:
            rows = conn.execute(
                """
                SELECT year, round, institute_type, institute, academic_program,
                       quota, seat_type, gender, opening_rank_raw, closing_rank_raw
                FROM or_cr
                WHERE year = ? AND opening_rank IS NOT NULL AND closing_rank IS NOT NULL
                ORDER BY ABS(RANDOM())
                LIMIT ?
                """,
                (yr, sample_size_per_year),
            ).fetchall()
            spot_samples.extend(dict(r) for r in rows)

        report = {
            "total_rows": total_rows,
            "years_present": years,
            "by_year_round": by_year_round,
            "by_institute_type": by_inst_type,
            "distinct_quotas": distinct_quotas,
            "distinct_seat_types": distinct_seats,
            "distinct_genders": distinct_genders,
            "anomalies": anomalies,
            "spot_check_samples": spot_samples,
        }
    finally:
        conn.close()

    settings.staging_dir.mkdir(parents=True, exist_ok=True)
    sample_path = settings.staging_dir / "orcr_spot_check_sample.json"
    sample_path.write_text(json.dumps(spot_samples, indent=2), encoding="utf-8")

    md_lines = [
        "# Phase 1 — JoSAA OR-CR Data Audit Report",
        "",
        f"- **Total Rows (SQLite):** `{total_rows:,}`",
        f"- **Years Present:** `{years}`",
        f"- **Quotas:** `{distinct_quotas}`",
        f"- **Seat Types:** `{distinct_seats}`",
        f"- **Genders:** `{distinct_genders}`",
        "",
        "## Institute Types",
        "| Type | Distinct Institutes | Rows |",
        "|---|---|---|",
    ]
    for item in by_inst_type:
        md_lines.append(f"| {item['institute_type']} | {item['institutes']} | {item['rows']:,} |")

    md_lines.extend([
        "",
        "## Anomaly Checks",
        "| Check | Count |",
        "|---|---|",
    ])
    for k, v in anomalies.items():
        md_lines.append(f"| `{k}` | {v:,} |")

    md_lines.extend([
        "",
        "## Year × Round Coverage",
        "| Year | Round | Rows |",
        "|---|---|---|",
    ])
    for item in by_year_round:
        md_lines.append(f"| {item['year']} | {item['round']} | {item['rows']:,} |")

    md_path = settings.staging_dir / "phase1_audit_report.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report
