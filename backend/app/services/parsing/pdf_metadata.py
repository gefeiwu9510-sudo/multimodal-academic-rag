"""Extract year, authors, and title from PDF bytes for display naming."""

from __future__ import annotations

import re
from io import BytesIO


def _clean(value: str | None) -> str | None:
    if not value:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def extract_pdf_metadata(pdf_bytes: bytes) -> dict[str, str | None]:
    year: str | None = None
    authors: str | None = None
    title: str | None = None

    try:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(pdf_bytes))
        meta = reader.metadata
        if meta:
            title = _clean(meta.title)
            authors = _clean(meta.author)
            if meta.creation_date:
                year = str(meta.creation_date.year)
    except Exception:
        pass

    if not year:
        head = pdf_bytes[:120_000].decode("latin-1", errors="ignore")
        match = re.search(r"/CreationDate\s*\(D:(\d{4})", head)
        if match:
            year = match.group(1)

    return {"year": year, "authors": authors, "title": title}


def format_paper_title(
    *,
    year: str | None,
    authors: str | None,
    title: str | None,
    fallback: str,
) -> str:
    core = _clean(title) or _clean(fallback) or "Untitled"
    parts: list[str] = []
    if year:
        parts.append(year)
    if authors:
        parts.append(authors)
    parts.append(core)
    return " - ".join(parts)[:512]
