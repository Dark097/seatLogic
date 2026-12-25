"""Offline PDF downloader & extractor for JoSAA official documents.

Uses:
- PyMuPDF (fitz) for fast page-by-page prose extraction + heading detection.
- PDFPlumber for structured table extraction (Markdown + JSON rows).

Writes human-inspectable outputs to `data/staging/pdfs/<year>/` BEFORE any
chunking or embedding happens.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf  # PyMuPDF
import pdfplumber
import requests

from src.config.settings import settings

PHASE2_PDF_SOURCES: list[dict[str, Any]] = [
    {
        "year": 2026,
        "doc_id": "business_rules_2026",
        "doc_type": "business_rules",
        "title": "JoSAA Business Rules 2026",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2026/06/20260601632081678.pdf",
    },
    {
        "year": 2026,
        "doc_id": "top_20_percentile_2026",
        "doc_type": "eligibility_cutoff",
        "title": "Top 20 Percentile Category-wise Cut-off Marks 2026",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2026/06/202606131405695789.pdf",
    },
    {
        "year": 2025,
        "doc_id": "business_rules_2025",
        "doc_type": "business_rules",
        "title": "JoSAA Business Rules 2025 (Updated 20-06-2025)",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2025/05/2025062021.pdf",
    },
    {
        "year": 2025,
        "doc_id": "special_eligibility_nit_plus_2025",
        "doc_type": "eligibility_restrictions",
        "title": "Special Eligibility Criteria / Restrictions in NIT+ System 2025",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2025/05/2025060767.pdf",
    },
    {
        "year": 2025,
        "doc_id": "preparatory_courses_2025",
        "doc_type": "preparatory_courses",
        "title": "List of Preparatory Courses 2025",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2025/05/2025052943.pdf",
    },
]

_HEADING_RE = re.compile(
    r"^(?:(?:CHAPTER|ANNEXURE|SECTION|APPENDIX)\s+[IVX\d]+|\d+(?:\.\d+){0,2}\s+[A-Z]).{2,100}$"
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_pdfs(sources: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    sources = sources or PHASE2_PDF_SOURCES
    headers = {"User-Agent": "Mozilla/5.0"}
    manifest: list[dict[str, Any]] = []

    for item in sources:
        year_dir = settings.raw_dir / "pdfs" / str(item["year"])
        year_dir.mkdir(parents=True, exist_ok=True)
        dest = year_dir / f"{item['doc_id']}.pdf"

        if not dest.exists() or dest.stat().st_size == 0:
            resp = requests.get(item["url"], headers=headers, timeout=60)
            resp.raise_for_status()
            dest.write_bytes(resp.content)

        manifest.append({
            **item,
            "local_path": str(dest.relative_to(settings.raw_dir.parents[1])),
            "size_kb": round(dest.stat().st_size / 1024, 1),
            "sha256": _sha256(dest),
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        })

    manifest_path = settings.raw_dir / "pdfs" / "pdf_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def _table_to_markdown(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    header = rows[0]
    body = rows[1:]
    col_count = max(len(r) for r in rows)

    def _pad(row: list[str]) -> str:
        padded = row + [""] * (col_count - len(row))
        return "| " + " | ".join(cell.replace("|", "\\|") for cell in padded) + " |"

    lines = [_pad(header), "| " + " | ".join(["---"] * col_count) + " |"]
    for row in body:
        lines.append(_pad(row))
    return "\n".join(lines)


def _clean_cell(val: Any) -> str:
    if val is None:
        return ""
    return re.sub(r"\s+", " ", str(val)).strip()


def _detect_heading(text: str, fallback: str) -> str:
    for line in text.splitlines()[:12]:
        stripped = line.strip()
        if stripped and _HEADING_RE.match(stripped):
            return stripped
    return fallback


def extract_single_pdf(entry: dict[str, Any]) -> dict[str, Any]:
    pdf_path = settings.raw_dir.parents[1] / entry["local_path"]
    out_dir = settings.staging_dir / "pdfs" / str(entry["year"])
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. PyMuPDF: fast page-level prose extraction
    pages: list[dict[str, Any]] = []
    current_heading = entry["title"]
    with pymupdf.open(pdf_path) as doc:
        page_count = len(doc)
        for idx, page in enumerate(doc, start=1):
            text = page.get_text("text") or ""
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            current_heading = _detect_heading(text, current_heading)
            pages.append({
                "page_num": idx,
                "section_heading": current_heading,
                "char_count": len(text),
                "text": text,
            })

    # 2. PDFPlumber: structured table extraction
    tables: list[dict[str, Any]] = []
    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            extracted = page.extract_tables() or []
            for t_idx, raw_table in enumerate(extracted, start=1):
                cleaned_rows = [
                    [_clean_cell(cell) for cell in row]
                    for row in raw_table
                    if row and any(_clean_cell(cell) for cell in row)
                ]
                if len(cleaned_rows) < 2:
                    continue
                table_id = f"{entry['doc_id']}_p{idx}_t{t_idx}"
                tables.append({
                    "table_id": table_id,
                    "page_num": idx,
                    "row_count": len(cleaned_rows),
                    "col_count": max(len(r) for r in cleaned_rows),
                    "rows": cleaned_rows,
                    "markdown": _table_to_markdown(cleaned_rows),
                })

    payload = {
        "metadata": {
            "doc_id": entry["doc_id"],
            "doc_type": entry["doc_type"],
            "title": entry["title"],
            "year": entry["year"],
            "source_url": entry["url"],
            "page_count": page_count,
            "table_count": len(tables),
            "empty_pages": sum(1 for p in pages if p["char_count"] < 20),
        },
        "pages": pages,
        "tables": tables,
    }

    json_path = out_dir / f"{entry['doc_id']}.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Small human-friendly Markdown preview (first 3 pages + first 3 tables)
    preview_lines = [
        f"# {entry['title']} ({entry['year']})",
        "",
        f"- **Source URL:** {entry['url']}",
        f"- **Pages:** `{page_count}` | **Tables extracted:** `{len(tables)}` | **Empty pages:** `{payload['metadata']['empty_pages']}`",
        "",
        "## Sample Pages (for manual inspection)",
    ]
    for p in pages[:3]:
        preview_lines.extend([
            f"### Page {p['page_num']} — {p['section_heading']}",
            p["text"][:1500] + ("..." if len(p["text"]) > 1500 else ""),
            "",
        ])
    if tables:
        preview_lines.append("## Sample Extracted Tables (for manual inspection)")
        for t in tables[:3]:
            preview_lines.extend([
                f"### `{t['table_id']}` (Page {t['page_num']}, {t['row_count']} rows)",
                t["markdown"],
                "",
            ])

    preview_path = out_dir / f"{entry['doc_id']}_preview.md"
    preview_path.write_text("\n".join(preview_lines), encoding="utf-8")
    return payload["metadata"]
