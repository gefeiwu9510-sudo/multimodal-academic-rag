import httpx
import pytest

from app.services.rag.reranker import rerank


@pytest.mark.asyncio
async def test_rerank_returns_top_k_in_order(monkeypatch):
    docs = [
        {"id": "a", "text": "doc a"},
        {"id": "b", "text": "doc b"},
        {"id": "c", "text": "doc c"},
    ]

    async def mock_post(self, url, json=None, headers=None, timeout=None):
        class Resp:
            def raise_for_status(self):
                pass

            def json(self):
                return {
                    "results": [
                        {"index": 2, "relevance_score": 0.9},
                        {"index": 0, "relevance_score": 0.7},
                    ]
                }

        return Resp()

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    result = await rerank("query", docs, top_k=2)
    assert len(result) == 2
    assert result[0]["id"] == "c"
