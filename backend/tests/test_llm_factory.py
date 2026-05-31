from unittest.mock import patch

from app.services.llm.base import LLMClient
from app.services.llm.factory import get_llm_client


def test_get_llm_client_returns_deepseek():
    with patch("app.services.llm.factory.get_llm_provider", return_value="deepseek"):
        client = get_llm_client()
    assert isinstance(client, LLMClient)
    assert client.model == "deepseek-chat"


def test_get_llm_client_returns_qwen():
    with patch("app.services.llm.factory.get_llm_provider", return_value="dashscope"):
        client = get_llm_client()
    assert client.model == "qwen-max"
