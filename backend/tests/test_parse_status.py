from app.db.models import ParseStatus
from app.services.parsing.status import resolve_parse_status


def test_info_warnings_resolve_to_ready():
    assert resolve_parse_status(["no_tables_detected"]) == ParseStatus.READY
    assert resolve_parse_status(["no_figures_detected"]) == ParseStatus.READY
    assert resolve_parse_status(["no_tables_detected", "no_figures_detected"]) == ParseStatus.READY


def test_blocking_warnings_resolve_to_partial():
    assert resolve_parse_status(["low_chunk_count"]) == ParseStatus.PARTIAL
    assert resolve_parse_status(["mineru_md_fallback"]) == ParseStatus.PARTIAL
    assert resolve_parse_status(["no_tables_detected", "low_chunk_count"]) == ParseStatus.PARTIAL
