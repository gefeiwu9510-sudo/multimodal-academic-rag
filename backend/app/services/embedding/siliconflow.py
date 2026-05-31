import httpx

from app.config import settings


async def embed_texts(texts: list[str]) -> list[list[float]]:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.siliconflow_base_url}/embeddings",
            json={"model": settings.embedding_model, "input": texts},
            headers={"Authorization": f"Bearer {settings.siliconflow_api_key}"},
            timeout=60.0,
        )
        response.raise_for_status()
        data = response.json()["data"]
        return [item["embedding"] for item in data]
