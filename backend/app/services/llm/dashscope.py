import httpx

from app.config import settings


class DashScopeClient:
    model = settings.dashscope_model

    async def chat_json(self, system: str, user: str) -> str:
        if not settings.dashscope_api_key:
            raise ValueError("DASHSCOPE_API_KEY is not configured")
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{settings.dashscope_base_url}/chat/completions",
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
                headers={"Authorization": f"Bearer {settings.dashscope_api_key}"},
                timeout=120.0,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
