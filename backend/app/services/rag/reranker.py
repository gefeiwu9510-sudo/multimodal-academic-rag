import httpx

from app.config import settings


async def rerank(query: str, documents: list[dict], top_k: int | None = None) -> list[dict]:
    if not documents:
        return []
    top_k = top_k or settings.rerank_top_k_final
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{settings.siliconflow_base_url}/rerank",
            json={
                "model": settings.rerank_model,
                "query": query,
                "documents": [d["text"] for d in documents],
                "top_n": top_k,
            },
            headers={"Authorization": f"Bearer {settings.siliconflow_api_key}"},
            timeout=60.0,
        )
        resp.raise_for_status()
        results = resp.json()["results"]
    return [documents[r["index"]] for r in results]
