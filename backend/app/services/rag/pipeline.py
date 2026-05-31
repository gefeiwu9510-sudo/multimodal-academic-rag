from app.db.models import Figure, Paper
from app.db.session import SessionLocal
from app.services.rag.figure_linker import link_figures
from app.services.rag.generator import generate_answer
from app.services.rag.reranker import rerank
from app.services.rag.retriever import retrieve_chunks


async def run_rag(
    query: str, paper_id: str | None = None, library_mode: bool = False
) -> dict:
    scope_paper_id = None if library_mode else paper_id
    candidates = await retrieve_chunks(query, paper_id=scope_paper_id)
    ranked = await rerank(query, candidates)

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
    figure_ids = [figure.id for figure in linked]

    answer = await generate_answer(query, ranked)
    answer.figure_ids = figure_ids

    citations = []
    for citation in answer.citations:
        cit = citation.model_dump()
        if library_mode:
            chunk = next((c for c in ranked if c["id"] == citation.ref_id), None)
            if chunk:
                paper = papers.get(chunk["paper_id"])
                cit["paper_id"] = chunk["paper_id"]
                cit["paper_title"] = paper.title if paper else None
        citations.append(cit)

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
