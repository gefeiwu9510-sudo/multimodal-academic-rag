import httpx
import pytest

from app.services.llm.deepseek import DeepSeekClient


@pytest.mark.asyncio
async def test_deepseek_chat_json_returns_content(monkeypatch):
    async def mock_post(self, url, json=None, headers=None, timeout=None):
        class Resp:
            def raise_for_status(self):
                pass

            def json(self):
                return {
                    "choices": [
                        {
                            "message": {
                                "content": '{"answer":"hi","citations":[],"figure_ids":[]}'
                            }
                        }
                    ]
                }

        return Resp()

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    monkeypatch.setattr(
        "app.services.llm.deepseek.settings.deepseek_api_key", "test-key"
    )
    client = DeepSeekClient()
    result = await client.chat_json("sys", "user")
    assert "answer" in result
