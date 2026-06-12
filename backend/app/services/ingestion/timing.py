"""Heuristic indexing duration estimates from PDF size and parser mode."""

_BYTES_PER_SEC = {
    "docling": 90_000,
    "mineru": 22_000,
    "stub": 500_000,
}
_MIN_SEC = {
    "docling": 25,
    "mineru": 60,
    "stub": 3,
}
_MAX_SEC = {
    "docling": 480,
    "mineru": 1200,
    "stub": 30,
}


def estimate_indexing_seconds(pdf_bytes_len: int, parser: str = "mineru") -> int:
    """Parser-specific estimate: Docling faster, MinerU slower."""
    rate = _BYTES_PER_SEC.get(parser, _BYTES_PER_SEC["mineru"])
    min_sec = _MIN_SEC.get(parser, _MIN_SEC["mineru"])
    max_sec = _MAX_SEC.get(parser, _MAX_SEC["mineru"])
    return max(min_sec, min(max_sec, pdf_bytes_len // rate))
