"""Phase 6: Expand official JoSAA PDF corpus to 2021-2026 & rebuild ChromaDB + KG.

Note: Official `josaa.nic.in/archive/` currently publishes Business Rules back to
2021 (2020 PDF is not hosted there). Numeric OR-CR cutoffs in SQLite cover all
7 years (2020-2026).
"""

from __future__ import annotations

import json
import time
from typing import Any

import psutil

from src.config.settings import settings
from src.ingestion.chunker import build_chunks_from_staging
from src.ingestion.graph_builder import build_knowledge_graph
from src.ingestion.pdf_extractor import (
    PHASE2_PDF_SOURCES,
    download_pdfs,
    extract_single_pdf,
)
from src.storage.vector_store import VectorStore

ADDITIONAL_PDF_SOURCES: list[dict[str, Any]] = [
    # 2025 extras (discovered on archive page)
    {
        "year": 2025,
        "doc_id": "special_eligibility_iit_2025",
        "doc_type": "eligibility_restrictions",
        "title": "Special Eligibility Criteria / Restrictions in IITs 2025",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2025/06/2025060175.pdf",
    },
    {
        "year": 2025,
        "doc_id": "top_20_percentile_2025",
        "doc_type": "eligibility_cutoff",
        "title": "Top 20 Percentile Category-wise Cut-off Marks 2025",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2026/06/20260613370763698.pdf",
    },
    # 2024
    {
        "year": 2024,
        "doc_id": "business_rules_2024",
        "doc_type": "business_rules",
        "title": "JoSAA Business Rules 2024 (Updated 27-06-2024)",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2024/06/2024062773.pdf",
    },
    {
        "year": 2024,
        "doc_id": "special_eligibility_iit_2024",
        "doc_type": "eligibility_restrictions",
        "title": "Special Eligibility Criteria / Restrictions in IITs 2024",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2024/06/2024060590.pdf",
    },
    {
        "year": 2024,
        "doc_id": "special_eligibility_nit_plus_2024",
        "doc_type": "eligibility_restrictions",
        "title": "Special Eligibility Criteria / Restrictions in NIT+ System 2024",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2024/06/2024060886.pdf",
    },
    # 2023
    {
        "year": 2023,
        "doc_id": "business_rules_2023",
        "doc_type": "business_rules",
        "title": "JoSAA Business Rules 2023 (Updated 07-06-2023)",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2023/06/2023061151.pdf",
    },
    {
        "year": 2023,
        "doc_id": "special_eligibility_iit_2023",
        "doc_type": "eligibility_restrictions",
        "title": "Restrictions at Institutes/Academic Programs in IITs 2023",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2023/06/2023060779.pdf",
    },
    {
        "year": 2023,
        "doc_id": "special_eligibility_nit_plus_2023",
        "doc_type": "eligibility_restrictions",
        "title": "Special Eligibility / Restrictions for NIT+ System 2023",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2023/06/2023061832.pdf",
    },
    # 2022
    {
        "year": 2022,
        "doc_id": "business_rules_2022",
        "doc_type": "business_rules",
        "title": "JoSAA Business Rules 2022",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2022/08/2022082439.pdf",
    },
    {
        "year": 2022,
        "doc_id": "special_eligibility_iit_2022",
        "doc_type": "eligibility_restrictions",
        "title": "Restrictions at Institutes-Academic Programs for IITs 2022",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2022/07/2022082317.pdf",
    },
    {
        "year": 2022,
        "doc_id": "special_eligibility_nit_plus_2022",
        "doc_type": "eligibility_restrictions",
        "title": "Special Eligibility / Restrictions at NIT+ System 2022",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2022/09/2022091065.pdf",
    },
    # 2021
    {
        "year": 2021,
        "doc_id": "business_rules_2021",
        "doc_type": "business_rules",
        "title": "JoSAA Business Rules 2021",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2022/03/2022033180.pdf",
    },
    {
        "year": 2021,
        "doc_id": "special_eligibility_iit_2021",
        "doc_type": "eligibility_restrictions",
        "title": "Restrictions at Institutes-Academic Programs for IITs 2021",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2022/03/2022033155.pdf",
    },
    {
        "year": 2021,
        "doc_id": "special_eligibility_nit_plus_2021",
        "doc_type": "eligibility_restrictions",
        "title": "Restrictions at Institutes-Academic Programs in NIT+ System 2021",
        "url": "https://cdnbbsr.s3waas.gov.in/s313111c20aee51aeb480ecbd988cd8cc9/uploads/2022/03/2022033114.pdf",
    },
]


def main() -> None:
    all_sources = PHASE2_PDF_SOURCES + ADDITIONAL_PDF_SOURCES
    print(f"1. Downloading/verifying {len(all_sources)} official JoSAA PDFs (2021-2026)...")
    manifest = download_pdfs(all_sources)

    print("2. Extracting any PDFs not yet staged in data/staging/pdfs/...")
    for entry in manifest:
        staged_json = settings.staging_dir / "pdfs" / str(entry["year"]) / f"{entry['doc_id']}.json"
        if staged_json.exists() and staged_json.stat().st_size > 0:
            print(f"   [skip cached] {entry['doc_id']}")
            continue
        print(f"   [extract] {entry['doc_id']} ({entry['size_kb']} KB)...")
        meta = extract_single_pdf(entry)
        print(
            f"     -> {meta['page_count']} pages, {meta['table_count']} tables, "
            f"{meta['empty_pages']} empty pages"
        )

    print("3. Chunking full staged PDF corpus...")
    chunks = build_chunks_from_staging()
    prose_n = sum(1 for c in chunks if c["metadata"]["chunk_type"] == "prose")
    table_n = sum(1 for c in chunks if c["metadata"]["chunk_type"] == "table")
    print(f"   Total chunks: {len(chunks)} (prose={prose_n}, table={table_n})")

    print("4. Rebuilding persistent ChromaDB index...")
    t0 = time.perf_counter()
    vs = VectorStore()
    embed_cfg = vs.rebuild_index(chunks, batch_size=64)
    elapsed = round(time.perf_counter() - t0, 1)
    print(f"   Rebuilt {embed_cfg['chunk_count']} chunks in {elapsed}s (dim={embed_cfg['dimension']})")

    print("5. Rebuilding NetworkX Knowledge Graph...")
    kg_info = build_knowledge_graph()
    print(f"   {json.dumps(kg_info)}")

    print("6. Verifying year-filtered retrieval isolation (2021-2026)...")
    all_isolated = True
    for yr in [2021, 2022, 2023, 2024, 2025, 2026]:
        hits = vs.search("Freeze Float Slide seat acceptance", top_k=2, year=yr)
        ok = bool(hits) and all(int(h["metadata"]["year"]) == yr for h in hits)
        all_isolated = all_isolated and ok
        top = hits[0] if hits else None
        if top:
            print(f"   [{yr}] OK={ok} score={top['score']} -> {top['metadata']['doc_id']} p.{top['metadata']['page_num']}")
        else:
            print(f"   [{yr}] NO HITS")

    rss_mb = round(psutil.Process().memory_info().rss / (1024 * 1024), 1)
    print(f"\nYear isolation passed: {all_isolated} | Process RSS: {rss_mb} MB")


if __name__ == "__main__":
    main()
