import httpx
import pytest

from app.services.embedding.siliconflow import embed_texts


@pytest.mark.asyncio
async def test_embed_texts_returns_vectors(monkeypatch):
    async def mock_post(self, url, json=None, headers=None, timeout=None):
        class Resp:
            def raise_for_status(self):
                pass

            def json(self):
                n = len(json["input"])
                return {"data": [{"embedding": [0.1, 0.2, 0.3]}] * n}

        return Resp()

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    vectors = await embed_texts(["hello"])
    assert len(vectors) == 1
    assert len(vectors[0]) == 3
