#!/usr/bin/env python3
"""
Run parser spike on benchmark PDFs.

Usage (from repo root):
  py -3.14 scripts/fetch_benchmark_pdfs.py
  cd backend && pip install -e ".[parser]"
  py -3.14 ../scripts/parser_spike.py

MinerU (Python 3.12 venv — run scripts/setup_mineru.ps1 first):
  C:\\Python314\\python.exe scripts/parser_spike.py --parsers mineru
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FIXTURES = ROOT / "docs" / "fixtures" / "papers"
MANIFEST = FIXTURES / "manifest.json"
REPORT = ROOT / "docs" / "parser-spike-report.json"

sys.path.insert(0, str(BACKEND))


@dataclass
class SpikeMetrics:
    parser: str
    pdf: str
    elapsed_sec: float
    chunk_count: int
    table_count: int
    figure_count: int
    warning_count: int
    warnings: list[str]
    error: str | None = None


def _run_stub(pdf_path: str):
    from app.services.parsing.stub_parser import StubParser

    return StubParser().parse(pdf_path)


def _run_docling(pdf_path: str):
    from app.services.parsing.docling_backend import parse_with_docling

    return parse_with_docling(pdf_path)


def _mineru_available() -> bool:
    venv_exe = ROOT / ".venv-mineru" / "Scripts" / "mineru.exe"
    if venv_exe.exists():
        return True
    venv_bin = ROOT / ".venv-mineru" / "bin" / "mineru"
    if venv_bin.exists():
        return True
    return shutil.which("mineru") is not None


def _run_mineru(pdf_path: str):
    from app.services.parsing.mineru_backend import parse_with_mineru

    return parse_with_mineru(pdf_path)


def _metrics(parser: str, pdf: str, t0: float, result, error: str | None = None) -> SpikeMetrics:
    if error:
        return SpikeMetrics(
            parser=parser,
            pdf=pdf,
            elapsed_sec=round(time.perf_counter() - t0, 2),
            chunk_count=0,
            table_count=0,
            figure_count=0,
            warning_count=0,
            warnings=[],
            error=error,
        )
    return SpikeMetrics(
        parser=parser,
        pdf=pdf,
        elapsed_sec=round(time.perf_counter() - t0, 2),
        chunk_count=len(result.chunks),
        table_count=len(result.tables),
        figure_count=len(result.figures),
        warning_count=len(result.warnings),
        warnings=list(result.warnings),
    )


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Parser spike on benchmark PDFs")
    ap.add_argument(
        "--parsers",
        default="stub,docling",
        help="Comma-separated: stub, docling, mineru (default: stub,docling)",
    )
    ap.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Max PDFs to process (0 = all). Sorted by file size ascending.",
    )
    ap.add_argument(
        "--pdfs",
        default="",
        help="Comma-separated filenames to run (overrides --limit)",
    )
    args = ap.parse_args()

    if not MANIFEST.exists():
        print("Run fetch_benchmark_pdfs.py first.", file=sys.stderr)
        return 1

    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    pdfs = []
    for entry in entries:
        path = FIXTURES / entry["filename"]
        if path.exists():
            pdfs.append(path)
        else:
            print(f"missing {path.name} — run scripts/fetch_benchmark_pdfs.py")

    if not pdfs:
        return 1

    if args.pdfs:
        names = {n.strip() for n in args.pdfs.split(",") if n.strip()}
        pdfs = [p for p in pdfs if p.name in names]
    elif args.limit > 0:
        pdfs = sorted(pdfs, key=lambda p: p.stat().st_size)[: args.limit]

    wanted = {p.strip() for p in args.parsers.split(",") if p.strip()}
    parsers: list[tuple[str, object]] = []

    if "stub" in wanted:
        parsers.append(("stub", _run_stub))
    if "docling" in wanted:
        if importlib.util.find_spec("docling"):
            parsers.append(("docling", _run_docling))
        else:
            print("docling not installed — skip (pip install -e '.[parser]' in backend/)")
    if "mineru" in wanted:
        if _mineru_available():
            parsers.append(("mineru", _run_mineru))
        else:
            print("mineru/magic-pdf not found — skip")

    results: list[dict] = []
    for pdf in pdfs:
        for name, fn in parsers:
            print(f"\n[{name}] {pdf.name}")
            t0 = time.perf_counter()
            try:
                result = fn(str(pdf))
                m = _metrics(name, pdf.name, t0, result)
                print(
                    f"  chunks={m.chunk_count} tables={m.table_count} "
                    f"figures={m.figure_count} ({m.elapsed_sec}s)"
                )
            except Exception as exc:
                m = _metrics(name, pdf.name, t0, None, error=str(exc))
                print(f"  ERROR: {exc}")
            results.append(asdict(m))

    merged: dict[tuple[str, str], dict] = {}
    if REPORT.exists():
        for row in json.loads(REPORT.read_text(encoding="utf-8")):
            merged[(row["parser"], row["pdf"])] = row
    for row in results:
        merged[(row["parser"], row["pdf"])] = row
    final = sorted(merged.values(), key=lambda r: (r["pdf"], r["parser"]))
    REPORT.write_text(json.dumps(final, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nReport: {REPORT} ({len(final)} rows)")
    _print_summary(final)
    return 0


def _print_summary(results: list[dict]) -> None:
    by_parser: dict[str, list[dict]] = {}
    for row in results:
        by_parser.setdefault(row["parser"], []).append(row)

    print("\n=== Summary (automated counts; manual accuracy in parser-spike.md) ===")
    for parser, rows in by_parser.items():
        ok = [r for r in rows if not r.get("error")]
        err = [r for r in rows if r.get("error")]
        if not ok:
            print(f"{parser}: all failed ({len(err)} errors)")
            continue
        avg_chunks = sum(r["chunk_count"] for r in ok) / len(ok)
        avg_tables = sum(r["table_count"] for r in ok) / len(ok)
        avg_figs = sum(r["figure_count"] for r in ok) / len(ok)
        print(
            f"{parser}: {len(ok)} ok, {len(err)} err | "
            f"avg chunks={avg_chunks:.1f} tables={avg_tables:.1f} figures={avg_figs:.1f}"
        )


if __name__ == "__main__":
    raise SystemExit(main())
