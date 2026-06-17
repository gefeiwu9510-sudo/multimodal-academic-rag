"""Heuristic indexing duration estimates from PDF shape and parse progress."""

from __future__ import annotations

from io import BytesIO

_LIMITS = {
    "mineru": (90, 1200),
    "docling": (25, 480),
    "stub": (3, 30),
}

# Post-parse embed phase: ~0.5–1.3 s/chunk (SiliconFlow bge-m3 API).
_EMBED_BASE_SEC = 8.0
_EMBED_SEC_PER_CHUNK = {"mineru": 0.55, "docling": 0.45, "stub": 0.05}


def count_pdf_pages(pdf_bytes: bytes) -> int:
    try:
        from pypdf import PdfReader

        return len(PdfReader(BytesIO(pdf_bytes)).pages)
    except Exception:
        return 0


def _fallback_pages(pdf_bytes_len: int) -> int:
    return max(1, pdf_bytes_len // 120_000)


def _bytes_per_page_kb(pdf_bytes_len: int, pages: int) -> float:
    return (pdf_bytes_len / max(pages, 1)) / 1024.0


def median_sec_per_page(samples: list[tuple[int, int]]) -> float | None:
    """Median indexing seconds/page from prior (pages, duration_sec) samples."""
    rates = [duration / pages for pages, duration in samples if pages > 0 and duration > 0]
    if len(rates) < 2:
        return None
    rates.sort()
    mid = len(rates) // 2
    return rates[mid] if len(rates) % 2 else (rates[mid - 1] + rates[mid]) / 2.0


def _mineru_upload_estimate(pages: int, pdf_bytes_len: int) -> int:
    """Coarse estimate before parsing (pages + layout density)."""
    bpp_kb = _bytes_per_page_kb(pdf_bytes_len, pages)
    if bpp_kb > 400:
        # Figure-heavy scans (e.g. LES 14p/8MB→175s).
        raw = 10 + pages * 9.2 + pages * 4.0
    elif bpp_kb < 160 and pages >= 10:
        # Long text-first arxiv (e.g. Attention 15p→131s); bpp alone overlaps short journals.
        raw = 8 + pages * 8.2 + pages * 0.35 * 2
    else:
        # Mixed academic layout (e.g. Nature 7p→103s).
        fig_est = pages * (1.1 if pages <= 10 else 0.75)
        raw = 10 + pages * 9.2 + fig_est * 3.8
    return int(raw)


def estimate_embed_seconds(chunk_count: int, parser: str = "mineru") -> int:
    rate = _EMBED_SEC_PER_CHUNK.get(parser, _EMBED_SEC_PER_CHUNK["mineru"])
    return int(_EMBED_BASE_SEC + max(0, chunk_count) * rate)


def estimate_after_parse(
    elapsed_sec: int,
    *,
    chunk_count: int,
    figure_count: int = 0,
    parser: str = "mineru",
) -> int:
    """Refined total after MinerU/Docling parse — embed + figure upload remain."""
    embed = estimate_embed_seconds(chunk_count, parser)
    figure_upload = int(max(0, figure_count) * 0.4)
    return max(elapsed_sec + 15, elapsed_sec + embed + figure_upload)


def estimate_indexing_seconds(
    pdf_bytes_len: int,
    parser: str = "mineru",
    *,
    page_count: int | None = None,
    history_sec_per_page: float | None = None,
) -> int:
    """Parser-specific estimate from page count and PDF density."""
    pages = page_count if page_count and page_count > 0 else _fallback_pages(pdf_bytes_len)
    min_sec, max_sec = _LIMITS.get(parser, _LIMITS["mineru"])

    if parser == "docling":
        raw = 15 + pages * 4
    elif parser == "stub":
        raw = 3 + pages * 1
    else:
        raw = _mineru_upload_estimate(pages, pdf_bytes_len)

    if history_sec_per_page:
        historical = history_sec_per_page * pages
        raw = 0.45 * raw + 0.55 * historical

    return max(min_sec, min(max_sec, int(raw)))


def load_history_sec_per_page(db, *, exclude_paper_id: str | None = None) -> float | None:
    """Median sec/page from recent completed indexings on this instance."""
    from app.db.models import Paper, ParseStatus

    query = (
        db.query(Paper)
        .filter(Paper.status.in_([ParseStatus.READY, ParseStatus.PARTIAL]))
        .order_by(Paper.created_at.desc())
        .limit(15)
    )
    if exclude_paper_id:
        query = query.filter(Paper.id != exclude_paper_id)

    samples: list[tuple[int, int]] = []
    for paper in query:
        stats = paper.parse_stats or {}
        pages = int(stats.get("pdf_pages") or 0)
        duration = int(stats.get("indexing_duration_sec") or 0)
        if pages > 0 and duration > 0:
            samples.append((pages, duration))
    return median_sec_per_page(samples)
