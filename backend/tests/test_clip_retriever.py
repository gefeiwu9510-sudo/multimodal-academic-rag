import json
from unittest.mock import patch

from app.services.rag.clip_retriever import (
    chunks_on_pages,
    index_path,
    save_page_index,
    search_pages,
)


def test_search_pages_returns_top_k(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "app.services.rag.clip_retriever._INDEX_ROOT",
        tmp_path,
    )
    paper_id = "p1"
    save_page_index(
        paper_id,
        [
            {"page": 1, "vector": [1.0, 0.0]},
            {"page": 2, "vector": [0.7, 0.7]},
            {"page": 3, "vector": [0.0, 1.0]},
        ],
    )
    with patch("app.services.rag.clip_retriever.encode_text", return_value=[1.0, 0.0]):
        hits = search_pages(paper_id, "query", top_k=2)
    assert len(hits) == 2
    assert hits[0]["page"] == 1
    assert index_path(paper_id).exists()


def test_chunks_on_pages_filters_by_page():
    chunks = [
        {"id": "a", "page_start": 1, "text": "one"},
        {"id": "b", "page_start": 2, "text": "two"},
    ]
    result = chunks_on_pages(chunks, {2})
    assert len(result) == 1
    assert result[0]["id"] == "b"
