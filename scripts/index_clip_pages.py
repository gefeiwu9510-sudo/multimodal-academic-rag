#!/usr/bin/env python3
"""
Build CPU CLIP page embeddings for papers in docs/eval/paper_map.json.

Requires: pip install -e ".[eval]" (torch, transformers, pypdfium2, Pillow)

Usage:
  C:\\Python314\\python.exe scripts/index_clip_pages.py
  C:\\Python314\\python.exe scripts/index_clip_pages.py --limit 5
"""

from __future__ import annotations

import argparse
import json
import sys
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
PAPER_MAP = ROOT / "docs" / "eval" / "paper_map.json"

sys.path.insert(0, str(BACKEND))


def _render_pages(pdf_bytes: bytes, *, scale: float = 1.5) -> list[tuple[int, object]]:
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(BytesIO(pdf_bytes))
    pages: list[tuple[int, object]] = []
    for idx in range(len(pdf)):
        page = pdf[idx]
        bitmap = page.render(scale=scale)
        pil = bitmap.to_pil()
        pages.append((idx + 1, pil))
    return pages


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="Max papers (0=all in map)")
    ap.add_argument("--scale", type=float, default=1.5, help="PDF render scale")
    args = ap.parse_args()

    if not PAPER_MAP.exists():
        print(f"Missing {PAPER_MAP}. Run scripts/prepare_eval.py first.", file=sys.stderr)
        return 1

    try:
        from app.services.rag.clip_retriever import encode_image, save_page_index
    except ImportError as exc:
        print(f"Install eval deps: pip install -e \".[eval]\" ({exc})", file=sys.stderr)
        return 1

    from app.db.models import Paper
    from app.db.session import SessionLocal
    from app.services.storage.factory import get_storage

    paper_map: dict[str, str] = json.loads(PAPER_MAP.read_text(encoding="utf-8"))
    items = list(paper_map.items())
    if args.limit > 0:
        items = items[: args.limit]

    storage = get_storage()
    db = SessionLocal()
    indexed = 0

    try:
        for arxiv_id, paper_id in items:
            paper = db.query(Paper).filter_by(id=paper_id).first()
            if not paper:
                print(f"skip {arxiv_id}: paper {paper_id} not in DB")
                continue
            pdf_bytes = storage.download_bytes(paper.oss_pdf_key)
            page_images = _render_pages(pdf_bytes, scale=args.scale)
            rows = []
            for page_no, pil in page_images:
                rows.append({"page": page_no, "vector": encode_image(pil)})
            out = save_page_index(paper_id, rows)
            indexed += 1
            print(f"indexed {arxiv_id} ({paper_id}): {len(rows)} pages -> {out}")
    finally:
        db.close()

    print(f"\nDone: {indexed} papers indexed")
    return 0 if indexed else 2


if __name__ == "__main__":
    raise SystemExit(main())
