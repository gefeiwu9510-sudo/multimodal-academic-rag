"""RAGAS-style generation quality evaluation."""

from __future__ import annotations

import json
from typing import Any

_FAITHFULNESS_SYSTEM = """You judge whether an answer is fully supported by the provided contexts.
Output JSON: {"faithfulness": <float 0.0-1.0>, "reason": "<short>"}
Score 1.0 when every factual claim in the answer appears in the contexts; 0.0 when unsupported."""

_RELEVANCY_SYSTEM = """You judge how relevant an answer is to the question.
Output JSON: {"answer_relevancy": <float 0.0-1.0>, "reason": "<short>"}
Score 1.0 when the answer directly addresses the question; 0.0 when off-topic."""


async def _judge_metric(system: str, question: str, answer: str, contexts: list[str]) -> dict:
    from app.services.llm.factory import get_llm_client

    ctx_block = "\n\n---\n\n".join(contexts[:8])
    user = f"Question:\n{question}\n\nContexts:\n{ctx_block}\n\nAnswer:\n{answer}"
    raw = await get_llm_client().chat_json(system, user)
    return json.loads(raw)


async def judge_faithfulness(question: str, answer: str, contexts: list[str]) -> float:
    data = await _judge_metric(_FAITHFULNESS_SYSTEM, question, answer, contexts)
    return float(data.get("faithfulness", 0.0))


async def judge_answer_relevancy(question: str, answer: str, contexts: list[str]) -> float:
    data = await _judge_metric(_RELEVANCY_SYSTEM, question, answer, contexts)
    return float(data.get("answer_relevancy", 0.0))


def _try_ragas_batch(rows: list[dict]) -> dict[str, float] | None:
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import answer_relevancy, faithfulness
    except ImportError:
        return None

    try:
        from openai import OpenAI
        from ragas.llms import llm_factory

        from app.config import settings

        if not settings.deepseek_api_key:
            return None
        client = OpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )
        llm = llm_factory(settings.deepseek_model, client=client)
        for metric in (faithfulness, answer_relevancy):
            metric.llm = llm

        dataset = Dataset.from_dict(
            {
                "question": [r["question"] for r in rows],
                "answer": [r["answer"] for r in rows],
                "contexts": [r["contexts"] for r in rows],
            }
        )
        result = evaluate(dataset, metrics=[faithfulness, answer_relevancy])
        scores = result.to_pandas().mean(numeric_only=True).to_dict()
        return {
            "faithfulness": float(scores.get("faithfulness", 0.0)),
            "answer_relevancy": float(scores.get("answer_relevancy", 0.0)),
        }
    except Exception:
        return None


async def evaluate_cases(cases: list[dict]) -> dict[str, Any]:
    """Evaluate QA cases; prefer ragas batch, fallback to per-case LLM judge."""
    rows: list[dict] = []
    details: list[dict] = []

    for case in cases:
        question = case["query_zh"]
        answer = (case.get("answer") or "").strip()
        contexts = case.get("contexts") or []
        if not answer:
            details.append({**case, "status": "skip_no_answer"})
            continue
        rows.append({"question": question, "answer": answer, "contexts": contexts})

    if not rows:
        return {
            "method": "none",
            "faithfulness": 0.0,
            "answer_relevancy": 0.0,
            "total": 0,
            "details": details,
        }

    ragas_scores = _try_ragas_batch(rows)
    if ragas_scores is not None:
        for row in rows:
            details.append(
                {
                    "question": row["question"][:80],
                    "method": "ragas",
                }
            )
        return {
            "method": "ragas",
            "faithfulness": ragas_scores["faithfulness"],
            "answer_relevancy": ragas_scores["answer_relevancy"],
            "total": len(rows),
            "details": details,
        }

    faith_scores: list[float] = []
    rel_scores: list[float] = []
    for row in rows:
        f = await judge_faithfulness(row["question"], row["answer"], row["contexts"])
        r = await judge_answer_relevancy(row["question"], row["answer"], row["contexts"])
        faith_scores.append(f)
        rel_scores.append(r)
        details.append(
            {
                "question": row["question"][:80],
                "faithfulness": f,
                "answer_relevancy": r,
                "method": "llm_judge",
            }
        )

    n = len(faith_scores)
    return {
        "method": "llm_judge",
        "faithfulness": sum(faith_scores) / n,
        "answer_relevancy": sum(rel_scores) / n,
        "total": n,
        "details": details,
    }
