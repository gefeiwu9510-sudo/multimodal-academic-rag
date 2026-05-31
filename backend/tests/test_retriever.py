from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.rag.retriever import retrieve_chunks


@pytest.mark.asyncio
async def test_retrieve_chunks_filters_by_paper_id():
    mock_hit = MagicMock(payload={"chunk_id": "c1"}, score=0.9)
    mock_chunk = MagicMock(
        id="c1",
        paper_id="p1",
        type=MagicMock(value="text"),
        text="t",
        section="Intro",
        page_start=1,
        page_end=1,
        mentioned_labels=[],
        structured=None,
    )
    with patch(
        "app.services.rag.retriever.embed_texts", new=AsyncMock(return_value=[[0.1] * 1024])
    ), patch("app.services.rag.retriever.VectorStore") as vector_store, patch(
        "app.services.rag.retriever.SessionLocal"
    ) as session_local:
        vector_store.return_value.search.return_value = [mock_hit]
        session_local.return_value.query.return_value.filter.return_value.all.return_value = [
            mock_chunk
        ]
        await retrieve_chunks("query", paper_id="p1")
        vector_store.return_value.search.assert_called_once_with(
            [0.1] * 1024, limit=25, paper_id="p1"
        )
