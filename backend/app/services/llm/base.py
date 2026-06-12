from collections.abc import AsyncIterator
from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMClient(Protocol):
    model: str

    async def chat_json(self, system: str, user: str) -> str:
        """Return raw JSON string from LLM."""

    def chat_json_stream(self, system: str, user: str) -> AsyncIterator[str]:
        """Stream raw JSON string tokens from LLM."""

    def chat_text_stream(self, system: str, user: str) -> AsyncIterator[str]:
        """Stream plain-text tokens from LLM (fastest first token)."""
