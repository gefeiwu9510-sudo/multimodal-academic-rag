#!/usr/bin/env python3
"""Download benchmark PDFs from arXiv (manifest in docs/fixtures/papers/)."""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "docs" / "fixtures" / "papers"
MANIFEST = FIXTURES / "manifest.json"
ARXIV_PDF = "https://arxiv.org/pdf/{id}.pdf"


def main() -> int:
    if not MANIFEST.exists():
        print(f"Missing manifest: {MANIFEST}", file=sys.stderr)
        return 1

    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    FIXTURES.mkdir(parents=True, exist_ok=True)
    ok, skip, fail = 0, 0, 0

    for entry in entries:
        paper_id = entry["id"]
        dest = FIXTURES / entry["filename"]
        if dest.exists() and dest.stat().st_size > 10_000:
            print(f"skip  {dest.name} ({dest.stat().st_size // 1024} KB)")
            skip += 1
            continue

        url = ARXIV_PDF.format(id=paper_id)
        print(f"fetch {paper_id} -> {dest.name}")
        try:
            urllib.request.urlretrieve(url, dest)
            ok += 1
        except OSError as exc:
            print(f"FAIL  {paper_id}: {exc}", file=sys.stderr)
            fail += 1

    print(f"\nDone: {ok} downloaded, {skip} skipped, {fail} failed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
