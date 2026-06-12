from app.services.parsing.mineru_backend import _figure_label_from_caption


def test_figure_label_from_caption_uses_fig_number():
    assert _figure_label_from_caption("Fig. 5. Model architecture.", 1) == "Figure 5"


def test_figure_label_from_caption_fallback_index():
    assert _figure_label_from_caption("Overview diagram", 3) == "Figure 3"
