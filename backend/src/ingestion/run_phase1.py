"""Run Phase 1 end-to-end: build `josaa.sqlite` and generate audit report."""

from __future__ import annotations

import json

from src.ingestion.orcr_loader import build_sqlite_from_csv
from src.ingestion.source_verifier import run_audit


def main() -> None:
    print("Building data/artifacts/josaa.sqlite (2020-2026)...")
    manifest = build_sqlite_from_csv(min_year=2020, max_year=2026)
    print(json.dumps(manifest, indent=2))

    print("\nRunning completeness & anomaly audit...")
    report = run_audit()
    print(f"Total SQLite rows: {report['total_rows']:,}")
    print(f"Years present: {report['years_present']}")
    print(f"Anomalies: {json.dumps(report['anomalies'], indent=2)}")
    print("Saved report to data/staging/phase1_audit_report.md")
    print("Saved spot-check sample to data/staging/orcr_spot_check_sample.json")


if __name__ == "__main__":
    main()
