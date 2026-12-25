"""Run Phase 2 end-to-end: download latest 2 years of official PDFs and stage extractions."""

from __future__ import annotations

from src.config.settings import settings
from src.ingestion.pdf_extractor import download_pdfs, extract_single_pdf


def main() -> None:
    print("Downloading latest 2 years (2025 & 2026) of official JoSAA PDFs...")
    manifest = download_pdfs()
    print(f"Downloaded/verified {len(manifest)} PDFs.")

    summaries = []
    for entry in manifest:
        print(f"Extracting {entry['doc_id']} ({entry['size_kb']} KB)...")
        meta = extract_single_pdf(entry)
        summaries.append(meta)
        print(
            f"  -> {meta['page_count']} pages, {meta['table_count']} tables, "
            f"{meta['empty_pages']} empty pages"
        )

    lines = [
        "# Phase 2 — PDF Extraction Inspection Report",
        "",
        "Review these staged extractions BEFORE we chunk or embed in Phase 3.",
        "",
        "| Year | Document | Type | Pages | Tables | Empty Pages | Preview |",
        "|---|---|---|---|---|---|---|",
    ]
    for s in summaries:
        preview = f"data/staging/pdfs/{s['year']}/{s['doc_id']}_preview.md"
        lines.append(
            f"| {s['year']} | {s['title']} | `{s['doc_type']}` | "
            f"{s['page_count']} | {s['table_count']} | {s['empty_pages']} | `{preview}` |"
        )

    report_path = settings.staging_dir / "phase2_inspection_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved inspection report to {report_path}")


if __name__ == "__main__":
    main()
