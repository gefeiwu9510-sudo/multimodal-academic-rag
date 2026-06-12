from app.db.models import ParseStatus

INFO_WARNINGS = frozenset({"no_tables_detected", "no_figures_detected"})


def resolve_parse_status(warnings: list[str]) -> ParseStatus:
    """Info-only warnings (missing tables/figures) still count as ready."""
    if any(w for w in warnings if w not in INFO_WARNINGS):
        return ParseStatus.PARTIAL
    return ParseStatus.READY
