from app.services.ingestion.timing import estimate_indexing_seconds


def test_estimate_indexing_seconds_docling_faster_than_mineru():
    size = 2_000_000
    docling = estimate_indexing_seconds(size, "docling")
    mineru = estimate_indexing_seconds(size, "mineru")
    assert docling < mineru


def test_estimate_indexing_seconds_clamps():
    assert estimate_indexing_seconds(0, "docling") == 25
    assert estimate_indexing_seconds(0, "mineru") == 60
    assert estimate_indexing_seconds(50_000_000, "mineru") == 1200
