from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.schemas.llm import AnswerJSON
from app.services.rag.pipeline import run_rag


@pytest.mark.asyncio
async def test_run_rag_returns_answer_and_figure_ids():
    mock_chunks = [
        {
            "id": "c1",
            "paper_id": "p1",
            "text": "t",
            "page_start": 1,
            "mentioned_labels": ["Figure 1"],
            "type": "text",
            "section": None,
            "score": 0.9,
        }
    ]
    mock_answer = AnswerJSON(answer="A", citations=[], figure_ids=[])

    with patch(
        "app.services.rag.pipeline.retrieve_chunks", new=AsyncMock(return_value=mock_chunks)
    ), patch(
        "app.services.rag.pipeline.rerank", new=AsyncMock(return_value=mock_chunks)
    ), patch(
        "app.services.rag.pipeline.generate_answer", new=AsyncMock(return_value=mock_answer)
    ), patch(
        "app.services.rag.pipeline.link_figures", return_value=[MagicMock(id="f1")]
    ), patch(
        "app.services.rag.pipeline.SessionLocal"
    ) as session_local:
        session_local.return_value.query.return_value.filter.return_value.all.return_value = []
        result = await run_rag("question?", paper_id="p1")
    assert result["answer"] == "A"
    assert "retrieval_snapshot" in result
