import json
from unittest.mock import AsyncMock, patch

import pytest

from app.services.rag.generator import generate_citations_only, stream_answer_text


@pytest.mark.asyncio
async def test_stream_answer_text_yields_plain_tokens():
    async def fake_stream(_s, _u):
        for part in ["Hel", "lo"]:
            yield part

    with patch("app.services.rag.generator.get_llm_client") as get_client:
        get_client.return_value.chat_text_stream = fake_stream
        tokens = [
            t
            async for t in stream_answer_text(
                "hi?", [{"id": "c1", "text": "data", "page_start": 1}]
            )
        ]
    assert tokens == ["Hel", "lo"]


@pytest.mark.asyncio
async def test_generate_citations_only():
    mock_json = json.dumps(
        {"citations": [{"ref_id": "c1", "type": "text", "page": 2}]}
    )
    with patch("app.services.rag.generator.get_llm_client") as get_client:
        get_client.return_value.chat_json = AsyncMock(return_value=mock_json)
        cites = await generate_citations_only(
            "Answer text", [{"id": "c1", "text": "data", "page_start": 2}]
        )
    assert cites[0].ref_id == "c1"
