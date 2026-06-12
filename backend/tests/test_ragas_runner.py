from unittest.mock import AsyncMock, patch

import pytest

from app.services.eval.ragas_runner import evaluate_cases, judge_faithfulness


@pytest.mark.asyncio
async def test_judge_faithfulness_parses_score():
    with patch("app.services.llm.factory.get_llm_client") as get_client:
        get_client.return_value.chat_json = AsyncMock(
            return_value='{"faithfulness": 0.85, "reason": "ok"}'
        )
        score = await judge_faithfulness("q", "a", ["ctx"])
    assert score == 0.85


@pytest.mark.asyncio
async def test_evaluate_cases_llm_judge_fallback():
    cases = [
        {
            "query_zh": "什么是 Transformer？",
            "answer": "基于注意力机制。",
            "contexts": ["The Transformer uses attention."],
        }
    ]
    with patch("app.services.eval.ragas_runner._try_ragas_batch", return_value=None), patch(
        "app.services.eval.ragas_runner.judge_faithfulness", AsyncMock(return_value=0.9)
    ), patch(
        "app.services.eval.ragas_runner.judge_answer_relevancy", AsyncMock(return_value=0.8)
    ):
        result = await evaluate_cases(cases)
    assert result["method"] == "llm_judge"
    assert result["faithfulness"] == 0.9
    assert result["answer_relevancy"] == 0.8
    assert result["total"] == 1
