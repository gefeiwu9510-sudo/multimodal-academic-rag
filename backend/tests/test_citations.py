from app.db.models import Figure
from app.schemas.llm import Citation
from app.services.rag.citations import enrich_citation, find_figure_for_citation, usable_bbox


def test_find_figure_by_exact_label():
    figures = [
        Figure(
            id="f1",
            paper_id="p1",
            label="Figure 10",
            caption="",
            page=4,
            bbox=[0.1, 0.2, 0.9, 0.5],
            oss_image_key="k1",
            oss_thumb_key="k2",
        )
    ]
    found = find_figure_for_citation("Figure 10", ["Figure 10"], figures)
    assert found is not None
    assert found.page == 4


def test_enrich_figure_citation_attaches_figure_bbox():
    figures = [
        Figure(
            id="f1",
            paper_id="p1",
            label="Figure 2",
            caption="",
            page=3,
            bbox=[0.2, 0.3, 0.8, 0.7],
            oss_image_key="k1",
            oss_thumb_key="k2",
        )
    ]
    chunk = {
        "id": "c1",
        "paper_id": "p1",
        "type": "text",
        "page_start": 2,
        "mentioned_labels": ["Figure 2"],
        "section": "Methods",
        "text": "The model uses attention layers throughout.",
        "structured": {"bbox": [0.1, 0.15, 0.6, 0.22]},
    }
    cit = enrich_citation(
        Citation(ref_id="c1", type="figure", page=2, label="Figure 2"),
        chunk,
        figures,
    )
    assert cit["page"] == 3
    assert cit["bbox"] == [0.2, 0.3, 0.8, 0.7]


def test_text_citation_uses_paragraph_bbox_not_figure():
    figures = [
        Figure(
            id="f1",
            paper_id="p1",
            label="Figure 2",
            caption="",
            page=3,
            bbox=[0.2, 0.3, 0.8, 0.7],
            oss_image_key="k1",
            oss_thumb_key="k2",
        )
    ]
    chunk = {
        "id": "c1",
        "paper_id": "p1",
        "type": "text",
        "page_start": 2,
        "mentioned_labels": ["Figure 2"],
        "section": "Methods",
        "text": "The model uses attention layers throughout.",
        "structured": {"bbox": [0.1, 0.15, 0.6, 0.22]},
    }
    cit = enrich_citation(
        Citation(ref_id="c1", type="text", page=2, label="Methods"),
        chunk,
        figures,
    )
    assert cit["page"] == 2
    assert cit["bbox"] == [0.1, 0.15, 0.6, 0.22]
    assert cit["excerpt"] == "The model uses attention layers throughout."


def test_usable_bbox_rejects_full_page():
    assert usable_bbox([0.0, 0.0, 1.0, 1.0]) is None
