from unittest.mock import MagicMock

from app.services.rag.figure_linker import link_figures


def test_link_figures_from_mentioned_labels():
    chunks = [{"paper_id": "p1", "mentioned_labels": ["Figure 3", "Table 2"]}]
    fig3 = MagicMock(id="f3", label="Figure 3", paper_id="p1", caption="Results")
    fig5 = MagicMock(id="f5", label="Figure 5", paper_id="p1", caption="Architecture")
    result = link_figures(chunks, [fig3, fig5], query="What do results show?")
    ids = [figure.id for figure in result]
    assert "f3" in ids
    assert "f5" not in ids
