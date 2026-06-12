import json
from collections.abc import AsyncIterator

import httpx


async def _iter_sse_tokens(resp: httpx.Response) -> AsyncIterator[str]:
    async for line in resp.aiter_lines():
        if not line.startswith("data: "):
            continue
        payload = line[6:].strip()
        if payload == "[DONE]":
            break
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            continue
        delta = data.get("choices", [{}])[0].get("delta", {}).get("content")
        if delta:
            yield delta


async def stream_chat_text(
    *,
    url: str,
    api_key: str,
    model: str,
    system: str,
    user: str,
    timeout: float = 120.0,
) -> AsyncIterator[str]:
    """Stream plain-text completion tokens (lowest time-to-first-token)."""
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream(
            "POST",
            url,
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.1,
                "stream": True,
            },
            headers={"Authorization": f"Bearer {api_key}"},
        ) as resp:
            resp.raise_for_status()
            async for token in _iter_sse_tokens(resp):
                yield token


async def stream_chat_json(
    *,
    url: str,
    api_key: str,
    model: str,
    system: str,
    user: str,
    timeout: float = 120.0,
) -> AsyncIterator[str]:
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream(
            "POST",
            url,
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.1,
                "response_format": {"type": "json_object"},
                "stream": True,
            },
            headers={"Authorization": f"Bearer {api_key}"},
        ) as resp:
            resp.raise_for_status()
            async for token in _iter_sse_tokens(resp):
                yield token
