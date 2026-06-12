from collections.abc import AsyncIterator

from app.db.models import Figure, Paper
from app.db.session import SessionLocal
from app.schemas.llm import AnswerJSON
from app.services.rag.citations import enrich_citation
from app.services.rag.figure_linker import link_figures
from app.services.rag.generator import (
    generate_answer,
    generate_citations_only,
    stream_answer_text,
)
from app.services.rag.reranker import rerank
from app.services.rag.retrieval_boost import boost_candidates, ensure_table_in_top
from app.services.rag.retriever import retrieve_chunks


async def _prepare_rag_retrieval(
    query: str,
    paper_id: str | None,
    library_mode: bool,
) -> dict:
    """Retrieval + rerank only — start LLM as soon as this returns."""
    scope_paper_id = None if library_mode else paper_id
    candidates = await retrieve_chunks(query, paper_id=scope_paper_id)
    boosted = boost_candidates(query, candidates)
    ranked = await rerank(query, boosted)
    ranked = ensure_table_in_top(query, ranked, boosted)

    paper_title = None
    if paper_id and not library_mode:
        db = SessionLocal()
        try:
            paper = db.query(Paper).filter_by(id=paper_id).first()
            paper_title = paper.title if paper else None
        finally:
            db.close()

    return {
        "ranked": ranked,
        "paper_title": paper_title,
        "paper_id": paper_id,
        "library_mode": library_mode,
        "query": query,
    }


def _attach_figures(ctx: dict) -> dict:
    """Figure linking deferred until after streaming starts / completes."""
    ranked = ctx["ranked"]
    query = ctx["query"]
    db = SessionLocal()
    try:
        paper_ids = {chunk["paper_id"] for chunk in ranked}
        figures = (
            db.query(Figure).filter(Figure.paper_id.in_(paper_ids)).all()
            if paper_ids
            else []
        )
        papers = {
            p.id: p for p in db.query(Paper).filter(Paper.id.in_(paper_ids)).all()
        }
    finally:
        db.close()

    linked = link_figures(ranked, figures, query)
    ctx["linked"] = linked
    ctx["figure_ids"] = [figure.id for figure in linked]
    ctx["papers"] = papers
    return ctx


def _finalize_rag(
    answer: AnswerJSON,
    ctx: dict,
) -> dict:
    ranked = ctx["ranked"]
    linked = ctx.get("linked", [])
    figure_ids = ctx.get("figure_ids", [])
    papers = ctx.get("papers", {})
    library_mode = ctx["library_mode"]

    answer.figure_ids = figure_ids
    chunk_map = {c["id"]: c for c in ranked}

    citations = []
    for citation in answer.citations:
        chunk = chunk_map.get(citation.ref_id)
        paper = papers.get(chunk["paper_id"]) if chunk and library_mode else None
        citations.append(
            enrich_citation(
                citation,
                chunk,
                linked,
                paper=paper,
                library_mode=library_mode,
            )
        )

    snapshot = {
        "chunk_ids": [c["id"] for c in ranked],
        "chunk_scores": [c.get("score") for c in ranked],
        "figure_ids": figure_ids,
    }
    return {
        "answer": answer.answer,
        "citations": citations,
        "figure_ids": figure_ids,
        "retrieval_snapshot": snapshot,
    }


async def _prepare_rag(
    query: str,
    paper_id: str | None,
    library_mode: bool,
) -> dict:
    ctx = await _prepare_rag_retrieval(query, paper_id, library_mode)
    return _attach_figures(ctx)


async def run_rag(
    query: str,
    paper_id: str | None = None,
    library_mode: bool = False,
    locale: str = "zh",
) -> dict:
    ctx = await _prepare_rag(query, paper_id, library_mode)
    answer = await generate_answer(
        query,
        ctx["ranked"],
        locale=locale,
        paper_title=ctx["paper_title"],
        figures=ctx["linked"],
    )
    return _finalize_rag(answer, ctx)


async def run_rag_stream(
    query: str,
    paper_id: str | None = None,
    library_mode: bool = False,
    locale: str = "zh",
) -> AsyncIterator[dict]:
    ctx = await _prepare_rag_retrieval(query, paper_id, library_mode)
    ctx = _attach_figures(ctx)
    yield {"type": "status", "phase": "generating"}

    parts: list[str] = []
    async for token in stream_answer_text(
        query,
        ctx["ranked"],
        locale=locale,
        paper_title=ctx["paper_title"],
        figures=ctx["linked"],
    ):
        parts.append(token)
        yield {"type": "token", "text": token}

    answer_text = "".join(parts)
    citations = await generate_citations_only(answer_text, ctx["ranked"])
    answer = AnswerJSON(answer=answer_text, citations=citations, figure_ids=[])
    result = _finalize_rag(answer, ctx)
    yield {"type": "done", **result}
