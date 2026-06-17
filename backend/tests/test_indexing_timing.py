from app.services.ingestion.timing import (
    estimate_after_parse,
    estimate_embed_seconds,
    estimate_indexing_seconds,
    median_sec_per_page,
)


def test_estimate_indexing_seconds_docling_faster_than_mineru():
    docling = estimate_indexing_seconds(2_000_000, "docling", page_count=20)
    mineru = estimate_indexing_seconds(2_000_000, "mineru", page_count=20)
    assert docling < mineru


def test_estimate_indexing_seconds_clamps():
    assert estimate_indexing_seconds(0, "docling", page_count=1) == 25
    assert estimate_indexing_seconds(0, "mineru", page_count=1) == 90
    assert estimate_indexing_seconds(0, "mineru", page_count=200) == 1200


def test_estimate_indexing_seconds_density_tiers():
    # Figure-heavy (LES-like).
    assert estimate_indexing_seconds(8_183_513, "mineru", page_count=14) == 194
    # Text-first arxiv (Attention-like).
    assert estimate_indexing_seconds(2_215_244, "mineru", page_count=15) == 141
    # Mixed two-column (Nature-like).
    assert estimate_indexing_seconds(931_097, "mineru", page_count=7) == 103


def test_estimate_indexing_seconds_blends_history():
    est = estimate_indexing_seconds(
        931_097, "mineru", page_count=7, history_sec_per_page=12.0
    )
    assert 90 <= est <= 98


def test_estimate_after_parse_uses_chunk_count():
    total = estimate_after_parse(90, chunk_count=75, figure_count=3, parser="mineru")
    assert 130 <= total <= 160


def test_estimate_embed_seconds_scales_with_chunks():
    assert estimate_embed_seconds(10) < estimate_embed_seconds(80)


def test_median_sec_per_page():
    assert median_sec_per_page([(7, 103), (14, 175), (15, 131)]) == 12.5
