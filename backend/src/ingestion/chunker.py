"""Heading- and table-aware chunker for staged JoSAA PDF JSON files.

Every emitted chunk carries strict citation metadata:
  chunk_id, doc_id, doc_type, title, year, page_num,
  section_heading, table_id, source_url, chunk_type
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from src.config.settings import settings


def _split_prose(text: str, max_chars: int = 1200, overlap_chars: int = 180) -> list[str]:
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            if len(para) > max_chars:
                # Hard window split with overlap for very long unbroken blocks
                start = 0
                while start < len(para):
                    end = start + max_chars
                    chunks.append(para[start:end].strip())
                    if end >= len(para):
                        break
                    start = end - overlap_chars
                current = ""
            else:
                tail = current[-overlap_chars:].strip() if current else ""
                current = f"{tail}\n\n{para}".strip() if tail else para
    if current:
        chunks.append(current)
    return chunks


def _split_table_markdown(markdown: str, max_chars: int = 1600) -> list[str]:
    if len(markdown) <= max_chars:
        return [markdown]
    lines = markdown.splitlines()
    if len(lines) <= 2:
        return [markdown]
    header = lines[:2]  # header row + separator
    data_rows = lines[2:]
    chunks: list[str] = []
    current_rows: list[str] = list(header)
    current_len = sum(len(x) + 1 for x in header)
    for row in data_rows:
        if current_len + len(row) + 1 > max_chars and len(current_rows) > 2:
            chunks.append("\n".join(current_rows))
            current_rows = list(header) + [row]
            current_len = sum(len(x) + 1 for x in current_rows)
        else:
            current_rows.append(row)
            current_len += len(row) + 1
    if len(current_rows) > 2:
        chunks.append("\n".join(current_rows))
    return chunks


def build_chunks_from_staging(staging_pdf_dir: Path | None = None) -> list[dict[str, Any]]:
    staging_pdf_dir = staging_pdf_dir or (settings.staging_dir / "pdfs")
    json_files = sorted(staging_pdf_dir.rglob("*.json"))
    all_chunks: list[dict[str, Any]] = []

    for jf in json_files:
        payload = json.loads(jf.read_text(encoding="utf-8"))
        meta = payload["metadata"]
        base_meta = {
            "doc_id": str(meta["doc_id"]),
            "doc_type": str(meta["doc_type"]),
            "title": str(meta["title"]),
            "year": int(meta["year"]),
            "source_url": str(meta["source_url"]),
        }

        # Prose chunks
        for page in payload.get("pages", []):
            pnum = int(page["page_num"])
            heading = str(page.get("section_heading") or meta["title"])
            parts = _split_prose(page.get("text", ""))
            for idx, part in enumerate(parts, start=1):
                if len(part) < 40:
                    continue
                chunk_id = f"{meta['doc_id']}_p{pnum}_c{idx}"
                all_chunks.append({
                    "chunk_id": chunk_id,
                    "text": part,
                    "metadata": {
                        **base_meta,
                        "page_num": pnum,
                        "section_heading": heading,
                        "table_id": "",
                        "chunk_type": "prose",
                    },
                })

        # Table chunks (keep header row repeated if split)
        for tbl in payload.get("tables", []):
            pnum = int(tbl["page_num"])
            tid = str(tbl["table_id"])
            parts = _split_table_markdown(tbl.get("markdown", ""))
            for idx, part in enumerate(parts, start=1):
                chunk_id = f"{tid}_c{idx}"
                all_chunks.append({
                    "chunk_id": chunk_id,
                    "text": f"[Table {tid} — Page {pnum} — {meta['title']}]\n{part}",
                    "metadata": {
                        **base_meta,
                        "page_num": pnum,
                        "section_heading": f"Table {tid}",
                        "table_id": tid,
                        "chunk_type": "table",
                    },
                })

    return all_chunks
