#!/usr/bin/env python3
"""
Upload benchmark PDFs from docs/fixtures/papers/, index them, write paper_map.json.

Requires SILICONFLOW_API_KEY (embeddings). OSS optional — uses local storage fallback.
MinerU: run scripts/setup_mineru.ps1 when PARSER=mineru.

Usage:
  C:\\Python314\\python.exe scripts/prepare_eval.py
  C:\\Python314\\python.exe scripts/prepare_eval.py --limit 2
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FIXTURES = ROOT / "docs" / "fixtures" / "papers"
MANIFEST = FIXTURES / "manifest.json"
PAPER_MAP = ROOT / "docs" / "eval" / "paper_map.json"

sys.path.insert(0, str(BACKEND))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="Max papers to index (0=all)")
    ap.add_argument("--force", action="store_true", help="Re-index even if arxiv_id already mapped")
    args = ap.parse_args()

    from app.config import settings
    from app.db.models import Paper, ParseStatus
    from app.db.session import SessionLocal
    from app.services.ingestion.worker import run_indexing
    from app.services.storage.factory import get_storage

    if not settings.siliconflow_api_key:
        print("SILICONFLOW_API_KEY required for embedding.", file=sys.stderr)
        return 1

    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.limit > 0:
        entries = entries[: args.limit]

    existing: dict[str, str] = {}
    if PAPER_MAP.exists():
        existing = json.loads(PAPER_MAP.read_text(encoding="utf-8"))

    paper_map = dict(existing)
    db = SessionLocal()

    try:
        for entry in entries:
            arxiv_id = entry["id"]
            if not args.force and arxiv_id in paper_map:
                paper = db.query(Paper).filter_by(id=paper_map[arxiv_id]).first()
                if paper and paper.status in (ParseStatus.READY, ParseStatus.PARTIAL):
                    print(f"skip {arxiv_id} (already indexed)")
                    continue

            pdf_path = FIXTURES / entry["filename"]
            if not pdf_path.exists():
                print(f"missing {pdf_path}", file=sys.stderr)
                continue

            paper_id = str(uuid.uuid4())
            oss_key = f"papers/{paper_id}.pdf"
            storage = get_storage()
            storage.upload_bytes(pdf_path.read_bytes(), oss_key, "application/pdf")

            paper = Paper(
                id=paper_id,
                title=entry.get("title") or entry["filename"],
                oss_pdf_key=oss_key,
                status=ParseStatus.PENDING,
            )
            db.add(paper)
            db.commit()

            print(f"index {arxiv_id} -> {paper_id} ({entry['filename']}) ...")
            run_indexing(paper_id)

            db.expire_all()
            paper = db.query(Paper).filter_by(id=paper_id).one()
            print(f"  status={paper.status.value} chunks={len(paper.chunks)} figures={len(paper.figures)}")
            paper_map[arxiv_id] = paper_id
    finally:
        db.close()

    PAPER_MAP.parent.mkdir(parents=True, exist_ok=True)
    PAPER_MAP.write_text(json.dumps(paper_map, indent=2), encoding="utf-8")
    print(f"\nWrote {PAPER_MAP} ({len(paper_map)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
