#!/usr/bin/env python3
"""Export MultiModeRAG technical documentation HTML to PDF."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HB = ROOT / "docs" / "handbook"

HTML_NAME = "MultiModeRAG-Technical-Documentation.html"
PDF_NAME = "MultiModeRAG-Technical-Documentation.pdf"


def _try_chrome(html: Path, pdf: Path) -> bool:
    candidates = [
        shutil.which("chrome"),
        shutil.which("msedge"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    url = html.resolve().as_uri()
    for exe in candidates:
        if not exe or not Path(exe).exists():
            continue
        pdf.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            exe,
            "--headless=new",
            "--disable-gpu",
            f"--print-to-pdf={pdf.resolve()}",
            url,
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=180)
            return pdf.exists() and pdf.stat().st_size > 1000
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError):
            continue
    return False


def _try_weasyprint(html: Path, pdf: Path) -> bool:
    try:
        from weasyprint import HTML  # type: ignore
    except ImportError:
        return False
    pdf.parent.mkdir(parents=True, exist_ok=True)
    HTML(filename=str(html)).write_pdf(str(pdf))
    return pdf.exists()


def main() -> int:
    html = HB / HTML_NAME
    pdf = HB / PDF_NAME
    if not html.exists():
        print(f"Missing: {html}", file=sys.stderr)
        return 1
    if _try_chrome(html, pdf):
        print(f"Wrote {pdf}")
        return 0
    if _try_weasyprint(html, pdf):
        print(f"Wrote {pdf} (weasyprint)")
        return 0
    print("Export failed.", file=sys.stderr)
    print("Tip: open HTML in browser → Print → Save as PDF", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
