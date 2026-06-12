from unittest.mock import AsyncMock, patch

import pytest

from app.services.eval.retrieval_ablation import eval_cross_lingual_case


@pytest.mark.asyncio
async def test_eval_cross_lingual_parse_and_visual():
    case = {
        "query_zh": "Transformer 结构",
        "expected_keywords_en": ["encoder", "decoder"],
    }
    parse_chunks = [{"text": "The encoder and decoder stacks.", "page_start": 1}]
    all_chunks = [
        {"text": "Unrelated intro.", "page_start": 1},
        {"text": "encoder decoder architecture", "page_start": 3},
    ]

    with patch(
        "app.services.eval.retrieval_ablation.retrieve_chunks",
        AsyncMock(return_value=parse_chunks),
    ), patch(
        "app.services.eval.retrieval_ablation.search_pages",
        return_value=[{"page": 3, "score": 0.9}],
    ), patch(
        "app.services.eval.retrieval_ablation._paper_chunks",
        return_value=all_chunks,
    ):
        result = await eval_cross_lingual_case(case, "paper-1", k=5)

    assert result["parse_hit"] is True
    assert result["visual_hit"] is True
    assert result["visual_pages"] == [3]
