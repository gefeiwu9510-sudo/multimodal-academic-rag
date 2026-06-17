"""Normalize bounding boxes to [x0, y0, x1, y1] with origin top-left, values 0–1."""


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


def bbox_area(bbox: list[float]) -> float:
    x0, y0, x1, y1 = bbox
    return max(0.0, x1 - x0) * max(0.0, y1 - y0)


def is_usable_highlight_bbox(bbox: list[float] | None, *, max_area: float = 0.92) -> bool:
    if not bbox or len(bbox) != 4:
        return False
    x0, y0, x1, y1 = bbox
    if x1 <= x0 or y1 <= y0:
        return False
    return bbox_area(bbox) < max_area


def from_docling_bbox(
    raw,
    *,
    page_w: float = 595.0,
    page_h: float = 842.0,
) -> list[float] | None:
    if raw is None:
        return None
    l = float(getattr(raw, "l", 0))
    t = float(getattr(raw, "t", 0))
    r = float(getattr(raw, "r", 0))
    b = float(getattr(raw, "b", 0))
    if r <= l:
        return None

    origin_raw = getattr(raw, "coord_origin", "TOPLEFT")
    origin = getattr(origin_raw, "value", origin_raw)
    origin = str(origin)
    x0 = clamp01(l / page_w)
    x1 = clamp01(r / page_w)
    if "BOTTOMLEFT" in origin:
        y_top = 1.0 - (t / page_h)
        y_bottom = 1.0 - (b / page_h)
        y0 = clamp01(min(y_top, y_bottom))
        y1 = clamp01(max(y_top, y_bottom))
    else:
        y0 = clamp01(min(t, b) / page_h)
        y1 = clamp01(max(t, b) / page_h)

    if y1 <= y0:
        return None
    return [x0, y0, x1, y1]


def _clamp_bbox(x0: float, y0: float, x1: float, y1: float) -> list[float] | None:
    norm = [clamp01(x0), clamp01(y0), clamp01(x1), clamp01(y1)]
    if norm[2] <= norm[0] or norm[3] <= norm[1]:
        return None
    return norm


def from_mineru_bbox(
    bbox: list[float] | None,
    *,
    page_w: float = 595.0,
    page_h: float = 842.0,
) -> list[float] | None:
    """MinerU content_list bbox: 0–1, 0–1000, or absolute PDF points."""
    if not bbox or len(bbox) != 4:
        return None
    x0, y0, x1, y1 = (float(v) for v in bbox)
    max_val = max(abs(x0), abs(y0), abs(x1), abs(y1))
    if max_val <= 1.5:
        return _clamp_bbox(x0, y0, x1, y1)
    if max_val <= 1000.0:
        # MinerU pipeline: each axis normalized to 0–1000 independently.
        return _clamp_bbox(x0 / 1000.0, y0 / 1000.0, x1 / 1000.0, y1 / 1000.0)
    return _clamp_bbox(x0 / page_w, y0 / page_h, x1 / page_w, y1 / page_h)
