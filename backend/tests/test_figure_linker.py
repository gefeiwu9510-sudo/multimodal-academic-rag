from unittest.mock import MagicMock

from app.services.rag.figure_linker import link_figures


def test_link_figures_from_mentioned_labels():
    chunks = [{"paper_id": "p1", "mentioned_labels": ["Figure 3", "Table 2"], "page_start": 4}]
    fig3 = MagicMock(id="f3", label="Figure 3", paper_id="p1", caption="Results", page=4)
    fig5 = MagicMock(id="f5", label="Figure 5", paper_id="p1", caption="Architecture", page=8)
    result = link_figures(chunks, [fig3, fig5], query="What do results show?")
    ids = [figure.id for figure in result]
    assert "f3" in ids
    assert "f5" not in ids


def test_link_figures_from_query_fig_number():
    chunks = [{"paper_id": "p1", "mentioned_labels": [], "page_start": 1}]
    fig5 = MagicMock(id="f5", label="Figure 5", paper_id="p1", caption="", page=6)
    result = link_figures(chunks, [fig5], query="请解释 Fig.5 的含义")
    assert [f.id for f in result] == ["f5"]


def test_link_figures_ignores_page_only_match():
    chunks = [{"paper_id": "p1", "mentioned_labels": [], "page_start": 7}]
    fig7 = MagicMock(id="f7", label="Figure 7", paper_id="p1", caption="", page=7)
    result = link_figures(chunks, [fig7], query="论文方法是什么？")
    assert result == []


def test_link_figures_requires_retrieval_chunks():
    fig1 = MagicMock(id="f1", label="Figure 1", paper_id="p1", caption="", page=1)
    assert link_figures([], [fig1], query="Fig.1") == []


def test_link_figures_caption_intent_without_number():
    chunks = [{"paper_id": "p1", "mentioned_labels": [], "page_start": 2}]
    fig2 = MagicMock(
        id="f2",
        label="Figure 2",
        paper_id="p1",
        caption="Multi-head attention mechanism",
        page=4,
    )
    fig5 = MagicMock(id="f5", label="Figure 5", paper_id="p1", caption="BLEU scores", page=9)
    result = link_figures(chunks, [fig2, fig5], query="多头注意力结构在哪个图里？")
    assert result and result[0].id == "f2"
