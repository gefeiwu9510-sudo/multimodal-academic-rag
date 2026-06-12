"""Docling integration for parser spike and production (when PARSER=docling)."""

from __future__ import annotations

import re

from app.services.ingestion.images import _PLACEHOLDER_PNG
from app.services.parsing.bbox import from_docling_bbox
from app.services.parsing.base import (
    ParseResult,
    ParsedChunk,
    ParsedFigure,
    ParsedTable,
)


def _page_from_prov(prov) -> int:
    if prov is None:
        return 1
    page_no = getattr(prov, "page_no", None)
    if page_no is not None:
        return int(page_no)
    if isinstance(prov, dict):
        return int(prov.get("page_no", 1))
    return 1


def _page_size(doc, page_no: int) -> tuple[float, float]:
    pages = getattr(doc, "pages", None)
    if pages:
        for key in (page_no, page_no - 1, str(page_no), str(page_no - 1)):
            page = pages.get(key) if hasattr(pages, "get") else None
            if page is None and hasattr(pages, "__getitem__"):
                try:
                    page = pages[key]
                except (KeyError, IndexError, TypeError):
                    page = None
            if page is not None:
                size = getattr(page, "size", None)
                if size is not None:
                    return float(getattr(size, "width", 595.0)), float(
                        getattr(size, "height", 842.0)
                    )
    return 595.0, 842.0


def _bbox_from_item(doc, prov_item) -> list[float] | None:
    if prov_item is None:
        return None
    page_no = _page_from_prov(prov_item)
    page_w, page_h = _page_size(doc, page_no)
    return from_docling_bbox(getattr(prov_item, "bbox", None), page_w=page_w, page_h=page_h)


def parse_with_docling(pdf_path: str) -> ParseResult:
    from docling.document_converter import DocumentConverter

    converter = DocumentConverter()
    conv = converter.convert(pdf_path)
    doc = conv.document

    title = "Untitled"
    meta = getattr(doc, "meta", None)
    if meta is not None:
        title = getattr(meta, "title", None) or title
    if title == "Untitled" and hasattr(doc, "name"):
        title = doc.name or title

    chunks: list[ParsedChunk] = []
    for item, _level in doc.iterate_items():
        text = getattr(item, "text", None) or ""
        text = text.strip()
        if not text or len(text) < 20:
            continue
        prov = getattr(item, "prov", None)
        prov0 = prov[0] if prov else None
        page = _page_from_prov(prov0)
        label = getattr(item, "label", None)
        section = str(label) if label else None
        chunks.append(
            ParsedChunk(
                section=section,
                page_start=page,
                page_end=page,
                text=text,
                bbox=_bbox_from_item(doc, prov0),
            )
        )

    if not chunks:
        md = doc.export_to_markdown()
        for block in re.split(r"\n{2,}", md):
            block = block.strip()
            if len(block) >= 40:
                chunks.append(
                    ParsedChunk(
                        section=None,
                        page_start=1,
                        page_end=1,
                        text=block,
                    )
                )

    tables: list[ParsedTable] = []
    table_idx = 0
    for item, _level in doc.iterate_items():
        if type(item).__name__ != "TableItem":
            continue
        table_idx += 1
        data = getattr(item, "data", None)
        headers: list[list[str]] = []
        rows: list[list[str]] = []
        if data is not None:
            grid = getattr(data, "grid", None) or getattr(data, "table_cells", None)
            if grid:
                flat = [
                    [str(getattr(c, "text", c) or "") for c in row]
                    for row in grid
                ]
                if flat:
                    headers = [flat[0]]
                    rows = flat[1:]
        prov0 = (
            getattr(item, "prov", [None])[0] if getattr(item, "prov", None) else None
        )
        page = _page_from_prov(prov0)
        tables.append(
            ParsedTable(
                label=f"Table {table_idx}",
                caption=getattr(item, "caption", "") or f"Table {table_idx}",
                page=page,
                bbox=_bbox_from_item(doc, prov0) or [0.0, 0.0, 1.0, 1.0],
                headers=headers or [["Col1", "Col2"]],
                rows=rows or [["—", "—"]],
            )
        )

    figures: list[ParsedFigure] = []
    fig_idx = 0
    for item, _level in doc.iterate_items():
        if type(item).__name__ != "PictureItem":
            continue
        fig_idx += 1
        prov0 = (
            getattr(item, "prov", [None])[0] if getattr(item, "prov", None) else None
        )
        page = _page_from_prov(prov0)
        fig_bbox = _bbox_from_item(doc, prov0) or [0.05, 0.05, 0.95, 0.95]
        image_bytes = b""
        try:
            from docling_core.types.doc import ImageRefMode

            pil = item.get_image(doc, ref_mode=ImageRefMode.EMBEDDED)
            if pil is not None:
                import io

                buf = io.BytesIO()
                pil.save(buf, format="PNG")
                image_bytes = buf.getvalue()
        except Exception:
            pass
        if not image_bytes:
            image_bytes = _PLACEHOLDER_PNG
        figures.append(
            ParsedFigure(
                label=f"Figure {fig_idx}",
                caption=getattr(item, "caption", "") or f"Figure {fig_idx}",
                page=page,
                bbox=fig_bbox,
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

    return ParseResult(
        title=title,
        chunks=chunks,
        tables=tables,
        figures=figures,
        warnings=warnings,
    )
