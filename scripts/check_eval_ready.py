#!/usr/bin/env python3
"""Check prerequisites for running docs/eval suites."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
ENV = ROOT / ".env"
PAPER_MAP = ROOT / "docs" / "eval" / "paper_map.json"
MANIFEST = ROOT / "docs" / "fixtures" / "papers" / "manifest.json"

sys.path.insert(0, str(BACKEND))

REQUIRED_KEYS = [
    "SILICONFLOW_API_KEY",
    "DEEPSEEK_API_KEY",
    "DASHSCOPE_API_KEY",
]
OPTIONAL_KEYS = [
    "OSS_ACCESS_KEY_ID",
    "OSS_BUCKET",
]


def _env_values() -> dict[str, str]:
    values: dict[str, str] = {}
    if not ENV.exists():
        return values
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        values[k.strip()] = v.strip()
    return values


def main() -> int:
    env = _env_values()
    ok = True

    print("=== Eval readiness ===\n")

    for key in REQUIRED_KEYS:
        if env.get(key):
            print(f"  OK  {key}")
        else:
            print(f"  MISSING  {key}")
            ok = False

    oss_ok = all(env.get(k) for k in OPTIONAL_KEYS)
    if oss_ok:
        print("  OK  OSS (Aliyun)")
    else:
        print("  OK  OSS not set — using local storage (backend/data/local_storage/)")

    if PAPER_MAP.exists():
        paper_map = json.loads(PAPER_MAP.read_text(encoding="utf-8"))
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        mapped = len(paper_map)
        needed = len(manifest)
        print(f"\n  paper_map.json: {mapped}/{needed} arxiv IDs mapped")
        if mapped < needed:
            print("  Run: C:\\Python314\\python.exe scripts/prepare_eval.py")
            ok = False
    else:
        print("\n  MISSING  docs/eval/paper_map.json")
        print("  Run: C:\\Python314\\python.exe scripts/prepare_eval.py")
        ok = False

    from app.db.models import Paper, ParseStatus
    from app.db.session import Base, SessionLocal, engine

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ready = (
            db.query(Paper)
            .filter(Paper.status.in_([ParseStatus.READY, ParseStatus.PARTIAL]))
            .count()
        )
        total = db.query(Paper).count()
        print(f"\n  Indexed papers (ready/partial): {ready}/{total}")
        if ready == 0:
            ok = False
    finally:
        db.close()

    mineru = ROOT / ".venv-mineru" / "Scripts" / "mineru.exe"
    if mineru.exists():
        print("  OK  MinerU .venv-mineru")
    else:
        print("  WARN  .venv-mineru missing (PARSER=mineru indexing will fail)")

    print()
    if ok:
        print("Ready. Run:")
        print("  C:\\Python314\\python.exe scripts/run_eval.py --suite all")
        return 0
    print("Not ready — fill .env keys and run prepare_eval.py first.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
