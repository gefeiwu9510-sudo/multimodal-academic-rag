"""MinerU integration for parser spike (uses project .venv-mineru, Python 3.12)."""

from __future__ import annotations

import json
import os
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

from app.services.parsing.base import (
    ParseResult,
    ParsedChunk,
    ParsedFigure,
    ParsedTable,
)

ROOT = Path(__file__).resolve().parents[4]
MINERU_VENV = ROOT / ".venv-mineru"
MINERU_OUT = ROOT / "data" / "mineru-parse"


def _mineru_exe() -> Path:
    win = MINERU_VENV / "Scripts" / "mineru.exe"
    if win.exists():
        return win
    posix = MINERU_VENV / "bin" / "mineru"
    if posix.exists():
        return posix
    raise FileNotFoundError(
        f"MinerU venv not found at {MINERU_VENV}. Run scripts/setup_mineru.ps1"
    )


def _compute_page_dims(items: list[dict]) -> dict[int, tuple[float, float]]:
    dims: dict[int, list[float]] = {}
    for item in items:
        bbox = item.get("bbox")
        if not bbox or len(bbox) != 4:
            continue
        page = int(item.get("page_idx", 0))
        cur = dims.setdefault(page, [595.0, 842.0])
        cur[0] = max(cur[0], float(bbox[2]) * 1.02)
        cur[1] = max(cur[1], float(bbox[3]) * 1.02)
    return {page: (width, height) for page, (width, height) in dims.items()}


def _norm_bbox(
    bbox: list[float] | None,
    page_w: float = 595.0,
    page_h: float = 842.0,
) -> list[float] | None:
    if not bbox or len(bbox) != 4:
        return None
    x0, y0, x1, y1 = (float(v) for v in bbox)
    if max(abs(x0), abs(y0), abs(x1), abs(y1)) <= 1.5:
        norm = [
            max(0.0, min(1.0, x0)),
            max(0.0, min(1.0, y0)),
            max(0.0, min(1.0, x1)),
            max(0.0, min(1.0, y1)),
        ]
    else:
        norm = [
            max(0.0, min(1.0, x0 / page_w)),
            max(0.0, min(1.0, y0 / page_h)),
            max(0.0, min(1.0, x1 / page_w)),
            max(0.0, min(1.0, y1 / page_h)),
        ]
    if norm[2] <= norm[0] or norm[3] <= norm[1]:
        return None
    return norm


class _SimpleTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._row: list[str] = []
        self._cell: list[str] = []
        self._in_cell = False

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "tr":
            self._row = []
        elif tag == "td":
            self._in_cell = True
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self._in_cell:
            self._row.append("".join(self._cell).strip())
            self._in_cell = False
        elif tag == "tr" and self._row:
            self.rows.append(self._row)

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cell.append(data)


def _parse_html_table(html: str) -> tuple[list[list[str]], list[list[str]]]:
    parser = _SimpleTableParser()
    parser.feed(html or "")
    if not parser.rows:
        return [["Col1", "Col2"]], [["—", "—"]]
    headers = [parser.rows[0]]
    rows = parser.rows[1:] if len(parser.rows) > 1 else [["—"]]
    return headers, rows


def _find_content_list(auto_dir: Path) -> Path | None:
    for name in ("*_content_list.json",):
        matches = sorted(auto_dir.glob(name))
        if matches:
            return matches[0]
    return None


_IMG_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
_FIG_CAPTION_RE = re.compile(r"(?:fig(?:ure)?\.?\s*)(\d+)", re.IGNORECASE)


def _collect_image_files(auto_dir: Path) -> list[Path]:
    found: list[Path] = []
    for folder in (auto_dir / "images", auto_dir.parent / "images", auto_dir):
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            if path.is_file() and path.suffix.lower() in _IMG_SUFFIXES:
                found.append(path)
    if found:
        return found
    return sorted(
        p
        for p in auto_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in _IMG_SUFFIXES
    )


def _figure_label_from_caption(caption: str, fallback_idx: int) -> str:
    match = _FIG_CAPTION_RE.search(caption)
    if match:
        return f"Figure {match.group(1)}"
    return f"Figure {fallback_idx}"


def _resolve_image_path(auto_dir: Path, img_rel: str) -> Path | None:
    if not img_rel:
        return None
    rel = Path(str(img_rel).replace("\\", "/"))
    candidates = [
        auto_dir / rel,
        auto_dir.parent / rel,
        auto_dir / rel.name,
        auto_dir.parent / rel.name,
    ]
    for path in candidates:
        if path.is_file():
            return path
    matches = sorted(auto_dir.rglob(rel.name))
    if matches:
        return matches[0]
    return None


def _load_content_list(auto_dir: Path) -> list[dict]:
    path = _find_content_list(auto_dir)
    if path is None:
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _extract_title(items: list[dict]) -> str:
    for item in items:
        if item.get("type") != "text":
            continue
        if item.get("text_level") in (1, 2):
            text = (item.get("text") or "").strip()
            if len(text) >= 5:
                return text[:500]
    for item in items:
        if item.get("type") == "text":
            text = (item.get("text") or "").strip()
            if len(text) >= 20:
                return text.split("\n", 1)[0].strip()[:500]
    return ""


def _title_from_markdown(text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()[:500]
    for block in re.split(r"\n{2,}", text):
        line = block.strip().split("\n", 1)[0].strip()
        if len(line) >= 10:
            return line[:500]
    return ""


def _build_from_content_list(
    items: list[dict], auto_dir: Path, title: str
) -> ParseResult:
    chunks: list[ParsedChunk] = []
    tables: list[ParsedTable] = []
    figures: list[ParsedFigure] = []
    section: str | None = None
    table_idx = 0
    fig_idx = 0
    image_pool = _collect_image_files(auto_dir)
    image_pool_idx = 0
    page_dims = _compute_page_dims(items)

    for item in items:
        kind = item.get("type", "")
        page_idx = int(item.get("page_idx", 0))
        page = page_idx + 1
        pw, ph = page_dims.get(page_idx, (595.0, 842.0))
        bbox = _norm_bbox(item.get("bbox"), pw, ph)

        if kind == "text":
            text = (item.get("text") or "").strip()
            if item.get("text_level") in (1, 2):
                section = text[:120] if text else section
            if len(text) >= 40:
                chunks.append(
                    ParsedChunk(
                        section=section,
                        page_start=page,
                        page_end=page,
                        text=text,
                        bbox=bbox,
                    )
                )
        elif kind == "table":
            table_idx += 1
            caption = ""
            cap = item.get("table_caption")
            if isinstance(cap, list):
                caption = " ".join(str(c) for c in cap)
            elif cap:
                caption = str(cap)
            headers, rows = _parse_html_table(item.get("table_body", ""))
            tables.append(
                ParsedTable(
                    label=f"Table {table_idx}",
                    caption=caption or f"Table {table_idx}",
                    page=page,
                    bbox=bbox or [0.0, 0.0, 0.0, 0.0],
                    headers=headers,
                    rows=rows,
                )
            )
        elif kind == "image":
            fig_idx += 1
            img_rel = item.get("img_path", "")
            img_path = _resolve_image_path(auto_dir, str(img_rel)) if img_rel else None
            if not img_path and image_pool_idx < len(image_pool):
                img_path = image_pool[image_pool_idx]
            image_pool_idx += 1
            if not img_path:
                continue
            image_bytes = img_path.read_bytes()
            cap = item.get("image_caption") or item.get("caption") or ""
            if isinstance(cap, list):
                cap = " ".join(str(c) for c in cap)
            caption = str(cap) or f"Figure {fig_idx}"
            figures.append(
                ParsedFigure(
                    label=_figure_label_from_caption(caption, fig_idx),
                    caption=caption,
                    page=page,
                    bbox=bbox or [0.0, 0.0, 0.0, 0.0],
                    image_bytes=image_bytes,
                )
            )

    warnings: list[str] = []
    if not tables:
        warnings.append("no_tables_detected")
    if not figures:
        warnings.append("no_figures_detected")
    if len(chunks) < 3:
        warnings.append("low_chunk_count")

    resolved_title = _extract_title(items) or title
    return ParseResult(
        title=resolved_title,
        chunks=chunks,
        tables=tables,
        figures=figures,
        warnings=warnings,
    )


def parse_with_mineru(pdf_path: str) -> ParseResult:
    pdf = Path(pdf_path)
    stem = pdf.stem
    out_dir = MINERU_OUT / stem
    out_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["HF_HUB_DISABLE_SYMLINKS"] = "1"
    env["MINERU_FORMULA_ENABLE"] = "false"

    cmd = [
        str(_mineru_exe()),
        "-p",
        str(pdf),
        "-o",
        str(out_dir),
        "-b",
        "pipeline",
        "-l",
        "en",
        "-f",
        "false",
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=1800,
        env=env,
        cwd=str(ROOT),
    )
    if proc.returncode != 0:
        err = proc.stderr or proc.stdout or "mineru failed"
        raise RuntimeError(err[-2000:])

    auto_dirs = list(out_dir.rglob("auto"))
    if not auto_dirs:
        raise RuntimeError(f"no MinerU auto output under {out_dir}")

    auto_dir = auto_dirs[0]
    items = _load_content_list(auto_dir)
    if not items:
        md_files = list(auto_dir.glob("*.md"))
        if not md_files:
            raise RuntimeError("no content_list.json or markdown from MinerU")
        text = md_files[0].read_text(encoding="utf-8", errors="replace")
        chunks = [
            ParsedChunk(section=None, page_start=1, page_end=1, text=block)
            for block in re.split(r"\n{2,}", text)
            if len(block.strip()) > 40
        ]
        return ParseResult(
            title=_title_from_markdown(text),
            chunks=chunks,
            tables=[],
            figures=[],
            warnings=["mineru_md_fallback"],
        )

    return _build_from_content_list(items, auto_dir, title="")
