import json
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.llm import AnswerJSON
from app.services.rag.generator import generate_answer


@pytest.mark.asyncio
async def test_generate_answer_parses_json():
    mock_json = json.dumps(
        {
            "answer": "The BLEU score is 27.3.",
            "citations": [{"ref_id": "c1", "type": "table", "page": 6, "label": "Table 2"}],
            "figure_ids": ["f3"],
        }
    )
    with patch("app.services.rag.generator.get_llm_client") as get_client:
        get_client.return_value.chat_json = AsyncMock(return_value=mock_json)
        result = await generate_answer(
            "BLEU score?", [{"id": "c1", "text": "Table data", "page_start": 6}]
        )
    assert isinstance(result, AnswerJSON)
    assert result.citations[0].label == "Table 2"
