from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMClient(Protocol):
    model: str

    async def chat_json(self, system: str, user: str) -> str:
        """Return raw JSON string from LLM."""
