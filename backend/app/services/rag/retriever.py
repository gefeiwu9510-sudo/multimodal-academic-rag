from app.config import settings
from app.db.models import Chunk
from app.db.session import SessionLocal
from app.services.embedding.siliconflow import embed_texts
from app.services.vector.qdrant import VectorStore


async def retrieve_chunks(query: str, paper_id: str | None = None) -> list[dict]:
    vector = (await embed_texts([query]))[0]
    hits = VectorStore().search(
        vector, limit=settings.rerank_top_k_recall, paper_id=paper_id
    )
    if not hits:
        return []

    chunk_ids = [h.payload["chunk_id"] for h in hits]
    db = SessionLocal()
    try:
        chunks = db.query(Chunk).filter(Chunk.id.in_(chunk_ids)).all()
    finally:
        db.close()

    chunk_map = {c.id: c for c in chunks}
    documents = []
    for hit in hits:
        chunk = chunk_map.get(hit.payload["chunk_id"])
        if not chunk:
            continue
        documents.append(
            {
                "id": chunk.id,
                "paper_id": chunk.paper_id,
                "type": chunk.type.value,
                "text": chunk.text,
                "section": chunk.section,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "mentioned_labels": chunk.mentioned_labels,
                "structured": chunk.structured,
                "score": hit.score,
            }
        )
    return documents
