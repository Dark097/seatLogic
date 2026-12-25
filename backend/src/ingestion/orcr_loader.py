"""Offline loader that cleans JoSAA OR-CR CSVs and builds `josaa.sqlite`.

Key guarantees:
- Preserves raw rank strings (e.g. "123P") alongside numeric rank + `is_preparatory`.
- Restricts to the configured 7-year window (default: 2020-2026).
- Creates SQLite indexes for fast, RAM-friendly queries in production.
- Writes `source_manifest.json` with provenance, SHA-256 checksum, and counts.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.config.settings import settings

SOURCE_URL = (
    "https://raw.githubusercontent.com/Harith-Y/JoSAA-CSAB-Closing-Rank-Predictor"
    "/main/data/josaa_ranks.csv"
)
SOURCE_REPO = "https://github.com/Harith-Y/JoSAA-CSAB-Closing-Rank-Predictor"
OFFICIAL_JOSAA_URL = "https://josaa.admissions.nic.in/Applicant/SeatAllotmentResult/currentorcr.aspx"

# Standard column name aliases across community JoSAA CSV exports
COLUMN_MAP = {
    "institute": "institute",
    "academic program name": "academic_program",
    "academic_program": "academic_program",
    "academic program": "academic_program",
    "quota": "quota",
    "seat type": "seat_type",
    "seat_type": "seat_type",
    "gender": "gender",
    "opening rank": "opening_rank_raw",
    "opening_rank": "opening_rank_raw",
    "closing rank": "closing_rank_raw",
    "closing_rank": "closing_rank_raw",
    "year": "year",
    "round": "round",
}


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def infer_institute_type(name: str) -> str:
    upper = name.upper()
    if "INDIAN INSTITUTE OF TECHNOLOGY" in upper or upper.startswith("IIT "):
        return "IIT"
    if "NATIONAL INSTITUTE OF TECHNOLOGY" in upper or "IIEST" in upper or "INDIAN INSTITUTE OF ENGINEERING SCIENCE" in upper:
        return "NIT+"
    if "INDIAN INSTITUTE OF INFORMATION TECHNOLOGY" in upper or "INTERNATIONAL INSTITUTE OF INFORMATION TECHNOLOGY" in upper:
        return "IIIT"
    return "GFTI"


def parse_rank(raw: str) -> tuple[int | None, int]:
    """Parse rank string like '1543' or '42P' -> (numeric_rank, is_preparatory)."""
    text = clean_text(raw).upper().replace(",", "")
    if not text or text in {"NAN", "NONE", "-", "NA"}:
        return None, 0
    is_prep = 1 if text.endswith("P") else 0
    digits = text[:-1] if is_prep else text
    if re.fullmatch(r"\d+(\.0+)?", digits):
        return int(float(digits)), is_prep
    return None, is_prep


def normalize_dataframe(df: pd.DataFrame, min_year: int = 2020, max_year: int = 2026) -> pd.DataFrame:
    renamed = {}
    for col in df.columns:
        key = clean_text(col).lower()
        if key in COLUMN_MAP:
            renamed[col] = COLUMN_MAP[key]
    df = df.rename(columns=renamed)

    required = [
        "institute",
        "academic_program",
        "quota",
        "seat_type",
        "gender",
        "opening_rank_raw",
        "closing_rank_raw",
        "year",
        "round",
    ]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Missing expected columns in raw CSV: {missing}. Found: {list(df.columns)}")

    out = df[required].copy()
    for col in ["institute", "academic_program", "quota", "seat_type", "gender", "opening_rank_raw", "closing_rank_raw"]:
        out[col] = out[col].map(clean_text)

    out["year"] = pd.to_numeric(out["year"], errors="coerce").astype("Int64")
    out["round"] = pd.to_numeric(
        out["round"].astype(str).str.extract(r"(\d+)")[0], errors="coerce"
    ).astype("Int64")

    out = out.dropna(subset=["year", "round"]).copy()
    out["year"] = out["year"].astype(int)
    out["round"] = out["round"].astype(int)
    out = out[(out["year"] >= min_year) & (out["year"] <= max_year)].copy()

    # Standardize common gender labels
    out["gender"] = out["gender"].replace({
        "Gender-Neutral": "Gender-Neutral",
        "Female-only (including Supernumerary)": "Female-Only",
        "Female-only": "Female-Only",
        "Female-Only (including Supernumerary)": "Female-Only",
    })

    open_parsed = out["opening_rank_raw"].map(parse_rank)
    close_parsed = out["closing_rank_raw"].map(parse_rank)
    out["opening_rank"] = [p[0] for p in open_parsed]
    out["closing_rank"] = [p[0] for p in close_parsed]
    out["is_preparatory"] = [1 if (o[1] or c[1]) else 0 for o, c in zip(open_parsed, close_parsed)]
    out["institute_type"] = out["institute"].map(infer_institute_type)

    # Deduplicate exact duplicate rows safely
    out = out.drop_duplicates(
        subset=[
            "year",
            "round",
            "institute",
            "academic_program",
            "quota",
            "seat_type",
            "gender",
            "opening_rank_raw",
            "closing_rank_raw",
        ]
    ).reset_index(drop=True)
    return out


def write_sqlite(df: pd.DataFrame, db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA journal_mode=DELETE;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        df.to_sql("or_cr", conn, index=False, if_exists="replace")

        indexes = [
            "CREATE INDEX idx_orcr_year_round ON or_cr (year, round);",
            "CREATE INDEX idx_orcr_filter ON or_cr (seat_type, gender, quota, year);",
            "CREATE INDEX idx_orcr_inst_type ON or_cr (institute_type, year);",
            "CREATE INDEX idx_orcr_inst_prog ON or_cr (institute, academic_program);",
            "CREATE INDEX idx_orcr_closing ON or_cr (closing_rank, year);",
        ]
        for sql in indexes:
            conn.execute(sql)
        conn.execute("ANALYZE;")
        conn.commit()
    finally:
        conn.close()


def build_sqlite_from_csv(
    csv_path: Path | None = None,
    db_path: Path | None = None,
    min_year: int = 2020,
    max_year: int = 2026,
) -> dict[str, Any]:
    csv_path = csv_path or (settings.raw_dir / "josaa_ranks.csv")
    db_path = db_path or settings.sqlite_db_path
    manifest_path = settings.artifacts_dir / "source_manifest.json"

    raw_df = pd.read_csv(csv_path, dtype=str, low_memory=False)
    raw_rows = len(raw_df)
    clean_df = normalize_dataframe(raw_df, min_year=min_year, max_year=max_year)
    write_sqlite(clean_df, db_path)

    manifest = {
        "artifact_version": "0.1.0-phase1",
        "built_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_name": "Harith-Y/JoSAA-CSAB-Closing-Rank-Predictor (compiled JoSAA CSV)",
        "source_repo": SOURCE_REPO,
        "source_url": SOURCE_URL,
        "official_reference_url": OFFICIAL_JOSAA_URL,
        "license_note": "No explicit SPDX license specified in GitHub repo; underlying data is public JoSAA counselling archive.",
        "raw_csv_path": str(csv_path.relative_to(settings.raw_dir.parents[1])),
        "raw_csv_sha256": compute_sha256(csv_path),
        "raw_row_count": raw_rows,
        "sqlite_path": str(db_path.relative_to(settings.artifacts_dir.parents[1])),
        "sqlite_row_count": int(len(clean_df)),
        "sqlite_size_mb": round(db_path.stat().st_size / (1024 * 1024), 2),
        "year_window_requested": [min_year, max_year],
        "years_present": sorted(int(y) for y in clean_df["year"].unique()),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
