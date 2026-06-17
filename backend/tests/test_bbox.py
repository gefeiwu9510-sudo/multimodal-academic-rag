from types import SimpleNamespace

from app.services.parsing.bbox import from_docling_bbox, from_mineru_bbox, is_usable_highlight_bbox


def test_from_docling_bbox_topleft():
    raw = SimpleNamespace(l=59.5, t=168.4, r=491.0, b=221.5, coord_origin="TOPLEFT")
    bbox = from_docling_bbox(raw, page_w=595.0, page_h=842.0)
    assert bbox is not None
    assert bbox[0] < bbox[2]
    assert bbox[1] < bbox[3]
    assert 0.19 < bbox[1] < 0.28


def test_from_docling_bbox_bottomleft():
    raw = SimpleNamespace(
        l=69.398,
        t=700.975878,
        r=527.4865121999997,
        b=688.0786442,
        coord_origin="BOTTOMLEFT",
    )
    bbox = from_docling_bbox(raw, page_w=595.0, page_h=842.0)
    assert bbox is not None
    assert bbox[0] < bbox[2]
    assert bbox[1] < bbox[3]
    assert bbox[1] < 0.25


def test_is_usable_highlight_bbox_rejects_full_page():
    assert not is_usable_highlight_bbox([0.0, 0.0, 1.0, 1.0])
    assert is_usable_highlight_bbox([0.05, 0.05, 0.95, 0.95])


def test_from_mineru_bbox_uses_1000_scale():
    # Left-column paragraph on a two-column page (Attention §3).
    bbox = from_mineru_bbox([127, 568, 624, 612])
    assert bbox is not None
    assert bbox[0] == 0.127
    assert bbox[2] == 0.624
    assert 0.56 < bbox[1] < 0.58
    assert 0.60 < bbox[3] < 0.62


def test_from_mineru_bbox_old_page_dims_would_have_inflated_x():
    # Regression: dividing by inferred page width (~636) stretched x1 to ~0.98.
    wrong_pw = 624 * 1.02
    inflated_x1 = 624 / wrong_pw
    assert inflated_x1 > 0.97
    bbox = from_mineru_bbox([127, 568, 624, 612])
    assert bbox is not None
    assert bbox[2] < 0.7
