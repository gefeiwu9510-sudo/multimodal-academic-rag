import json
from collections.abc import AsyncIterator

from app.schemas.llm import AnswerJSON, Citation
from app.services.llm.factory import get_llm_client

_LOCALE_NAMES = {"zh": "Chinese (中文)", "en": "English"}

_CITATIONS_SYSTEM = """Extract citations that support the given answer from the provided context chunks.
Output valid JSON: {"citations": [{"ref_id": "...", "type": "text|table|figure", "page": N, "label": optional, "section": optional}]}
Only use ref_ids present in the context. Return an empty citations array when none apply.
When the answer mentions a figure or table label (e.g. Fig. 3, 图5, Table 2), prefer type "figure" or "table" with the matching label."""


def build_system_prompt(locale: str = "zh") -> str:
    lang = _LOCALE_NAMES.get(locale, locale)
    return f"""You are an academic paper assistant helping the user understand a paper and related academic context.

When the provided context contains relevant information, answer using it and cite chunks via ref_id in the citations array.
When the question asks about information NOT in the context (e.g. journal or venue reputation, author background, field overview, publication impact), you MAY answer using general academic knowledge.
Clearly distinguish paper-based claims (with citations from context) from general knowledge (no citations; note it is not from the paper).
Never invent citations. The citations array must only reference ref_ids present in the provided context.
For numeric or tabular questions, answers MUST use values from table chunks in the context; cite the table ref_id.

Respond in {lang}. Use {lang} even if the user's question is brief or in another language.
Output valid JSON with keys: answer (string), citations (array), figure_ids (array).
Each citation: ref_id, type (text|table|figure), page, label (optional), section (optional).
Do NOT invent citations."""


def build_stream_system_prompt(locale: str = "zh") -> str:
    lang = _LOCALE_NAMES.get(locale, locale)
    return f"""You are an academic paper assistant helping the user understand a paper and related academic context.

Answer using the provided context when relevant.
When the question asks about information NOT in the context (e.g. journal reputation, author background), you MAY use general academic knowledge and note it is not from the paper.
When the context includes figures or tables relevant to the question, cite them by label in the answer (e.g. Fig. 3, 图5) rather than giving only vague prose.
For numeric or tabular questions, use exact values from table context chunks; do not guess numbers.

Respond in {lang}. Output ONLY the answer text — no JSON, no markdown code fences, no preamble."""


def _build_context(chunks: list[dict]) -> str:
    parts = []
    for chunk in chunks:
        header = f"[{chunk['id']}] p.{chunk['page_start']}"
        if chunk.get("section"):
            header += f" §{chunk['section']}"
        parts.append(f"{header}\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)


def _build_figures_context(figures: list) -> str:
    if not figures:
        return ""
    lines = []
    for figure in figures:
        cap = (figure.caption or "").strip()
        line = f"- {figure.label} (p.{figure.page})"
        if cap:
            line += f": {cap[:200]}"
        lines.append(line)
    return "Figures in this paper:\n" + "\n".join(lines)


def _figure_ref_hint(locale: str) -> str:
    if locale == "zh":
        return (
            "当回答涉及论文中的图、表、示意图或实验结果时，必须在正文中标注图表编号，"
            "例如（图3）、（Fig. 3）、（表2）。优先用具体图表编号支撑观点，避免仅做笼统文字描述。"
            "若上下文或 Figures 列表中有相关图表，回答中应主动引用。"
        )
    return (
        "When the answer involves figures, plots, diagrams, or tables from the paper, "
        "you MUST cite them by label in parentheses, e.g. (Fig. 3) or (Table 2). "
        "Prefer concrete figure/table references over vague prose when the context supports them."
    )


def _build_user_prompt(
    query: str,
    chunks: list[dict],
    *,
    paper_title: str | None = None,
    figures: list | None = None,
) -> str:
    paper_line = f"Paper: {paper_title}\n\n" if paper_title else ""
    figures_line = _build_figures_context(figures or [])
    figures_block = f"{figures_line}\n\n" if figures_line else ""
    return f"{paper_line}{figures_block}Context:\n{_build_context(chunks)}\n\nQuestion: {query}"


async def generate_answer(
    query: str,
    chunks: list[dict],
    *,
    locale: str = "zh",
    paper_title: str | None = None,
    figures: list | None = None,
) -> AnswerJSON:
    system = build_system_prompt(locale) + "\n" + _figure_ref_hint(locale)
    user = _build_user_prompt(
        query, chunks, paper_title=paper_title, figures=figures
    )
    raw = await get_llm_client().chat_json(system, user)
    data = json.loads(raw)
    return AnswerJSON(**data)


async def stream_answer_text(
    query: str,
    chunks: list[dict],
    *,
    locale: str = "zh",
    paper_title: str | None = None,
    figures: list | None = None,
) -> AsyncIterator[str]:
    """Stream answer prose immediately — no JSON wrapper (minimizes time-to-first-token)."""
    system = build_stream_system_prompt(locale) + "\n" + _figure_ref_hint(locale)
    user = _build_user_prompt(query, chunks, paper_title=paper_title, figures=figures)
    async for token in get_llm_client().chat_text_stream(system, user):
        if token:
            yield token


async def generate_citations_only(
    answer: str,
    chunks: list[dict],
) -> list[Citation]:
    if not chunks or not answer.strip():
        return []
    user = f"Context:\n{_build_context(chunks)}\n\nAnswer:\n{answer}"
    raw = await get_llm_client().chat_json(_CITATIONS_SYSTEM, user)
    data = json.loads(raw)
    return [Citation(**item) for item in data.get("citations", [])]
