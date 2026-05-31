import json

from app.schemas.llm import AnswerJSON
from app.services.llm.factory import get_llm_client

SYSTEM_PROMPT = """You are an academic paper assistant. Answer ONLY using the provided context.
If the answer is not in the context, say you cannot find it in the paper(s).
Respond in the same language as the user's question.
Output valid JSON with keys: answer (string), citations (array), figure_ids (array).
Each citation: ref_id, type (text|table|figure), page, label (optional), section (optional).
Do NOT invent citations."""


def _build_context(chunks: list[dict]) -> str:
    parts = []
    for chunk in chunks:
        header = f"[{chunk['id']}] p.{chunk['page_start']}"
        if chunk.get("section"):
            header += f" §{chunk['section']}"
        parts.append(f"{header}\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


async def generate_answer(query: str, chunks: list[dict]) -> AnswerJSON:
    user = f"Context:\n{_build_context(chunks)}\n\nQuestion: {query}"
    raw = await get_llm_client().chat_json(SYSTEM_PROMPT, user)
    data = json.loads(raw)
    return AnswerJSON(**data)
