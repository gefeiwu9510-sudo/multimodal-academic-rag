"""Parse-based vs CLIP visual page retrieval comparison."""

from __future__ import annotations

from app.db.models import Chunk, Figure
from app.db.session import SessionLocal
from app.services.rag.clip_retriever import (
    chunks_on_pages,
    figure_labels_on_pages,
    search_pages,
)
from app.services.rag.figure_linker import link_figures
from app.services.rag.retriever import retrieve_chunks


def _keyword_hit(chunks: list[dict], keywords: list[str]) -> bool:
    text = " ".join(c.get("text", "") or "" for c in chunks).lower()
    return any(kw.lower() in text for kw in keywords)


def _paper_chunks(paper_id: str) -> list[dict]:
    db = SessionLocal()
    try:
        rows = db.query(Chunk).filter(Chunk.paper_id == paper_id).all()
    finally:
        db.close()
    return [
        {
            "id": c.id,
            "paper_id": c.paper_id,
            "type": c.type.value,
            "text": c.text,
            "section": c.section,
            "page_start": c.page_start,
            "page_end": c.page_end,
            "mentioned_labels": c.mentioned_labels,
            "structured": c.structured,
        }
        for c in rows
    ]


def _paper_figures(paper_id: str) -> list:
    db = SessionLocal()
    try:
        return db.query(Figure).filter(Figure.paper_id == paper_id).all()
    finally:
        db.close()


async def eval_cross_lingual_case(case: dict, paper_id: str, *, k: int) -> dict:
    query = case["query_zh"]
    keywords = case["expected_keywords_en"]

    parse_chunks = await retrieve_chunks(query, paper_id=paper_id)
    parse_hit = _keyword_hit(parse_chunks[:k], keywords)

    visual_hit = False
    visual_pages: list[int] = []
    try:
        page_hits = search_pages(paper_id, query, top_k=k)
        visual_pages = [h["page"] for h in page_hits]
        all_chunks = _paper_chunks(paper_id)
        visual_chunks = chunks_on_pages(all_chunks, set(visual_pages))
        visual_hit = _keyword_hit(visual_chunks, keywords)
    except Exception as exc:
        return {
            "parse_hit": parse_hit,
            "visual_hit": False,
            "visual_error": str(exc),
            "visual_pages": visual_pages,
        }

    return {
        "parse_hit": parse_hit,
        "visual_hit": visual_hit,
        "visual_pages": visual_pages,
    }


async def eval_figure_case(case: dict, paper_id: str, *, k: int = 5) -> dict:
    query = case["query_zh"]
    expected = set(case["expected_figure_labels"])

    parse_chunks = await retrieve_chunks(query, paper_id=paper_id)
    figures = _paper_figures(paper_id)
    linked = link_figures(parse_chunks[:k], figures, query)
    parse_labels = {f.label for f in linked}
    parse_hit = bool(parse_labels & expected)

    visual_hit = False
    visual_pages: list[int] = []
    visual_labels: set[str] = set()
    try:
        page_hits = search_pages(paper_id, query, top_k=k)
        visual_pages = [h["page"] for h in page_hits]
        visual_labels = figure_labels_on_pages(figures, set(visual_pages))
        visual_hit = bool(visual_labels & expected)
    except Exception as exc:
        return {
            "parse_hit": parse_hit,
            "parse_labels": sorted(parse_labels),
            "visual_hit": False,
            "visual_error": str(exc),
            "visual_pages": visual_pages,
        }

    return {
        "parse_hit": parse_hit,
        "parse_labels": sorted(parse_labels),
        "visual_hit": visual_hit,
        "visual_labels": sorted(visual_labels),
        "visual_pages": visual_pages,
    }


def _rate(hits: int, total: int) -> float:
    return hits / total if total else 0.0


async def run_retrieval_ablation(
    cross_lingual_cases: list[dict],
    figure_cases: list[dict],
    paper_map: dict[str, str],
) -> dict:
    cl_details = []
    parse_hits_5 = parse_hits_25 = visual_hits_5 = visual_hits_25 = 0
    cl_total = 0

    for case in cross_lingual_cases:
        paper_id = paper_map.get(case["arxiv_id"])
        if not paper_id:
            cl_details.append({**case, "status": "skip_no_paper_id"})
            continue
        at5 = await eval_cross_lingual_case(case, paper_id, k=5)
        at25 = await eval_cross_lingual_case(case, paper_id, k=25)
        cl_total += 1
        if at5["parse_hit"]:
            parse_hits_5 += 1
        if at25["parse_hit"]:
            parse_hits_25 += 1
        if at5["visual_hit"]:
            visual_hits_5 += 1
        if at25["visual_hit"]:
            visual_hits_25 += 1
        cl_details.append(
            {
                "id": case["id"],
                "arxiv_id": case["arxiv_id"],
                "recall_at_5": {"parse": at5["parse_hit"], "visual": at5["visual_hit"]},
                "recall_at_25": {"parse": at25["parse_hit"], "visual": at25["visual_hit"]},
                "visual_pages_at_5": at5.get("visual_pages", []),
            }
        )

    fig_details = []
    fig_parse_hits = fig_visual_hits = 0
    fig_total = 0

    for case in figure_cases:
        paper_id = paper_map.get(case["arxiv_id"])
        if not paper_id:
            fig_details.append({**case, "status": "skip_no_paper_id"})
            continue
        result = await eval_figure_case(case, paper_id, k=5)
        fig_total += 1
        if result["parse_hit"]:
            fig_parse_hits += 1
        if result["visual_hit"]:
            fig_visual_hits += 1
        fig_details.append({"id": case["id"], **result})

    return {
        "cross_lingual": {
            "total": cl_total,
            "parse_recall_at_5": _rate(parse_hits_5, cl_total),
            "parse_recall_at_25": _rate(parse_hits_25, cl_total),
            "visual_recall_at_5": _rate(visual_hits_5, cl_total),
            "visual_recall_at_25": _rate(visual_hits_25, cl_total),
            "details": cl_details,
        },
        "figure_linkage": {
            "total": fig_total,
            "parse_hit_at_5": _rate(fig_parse_hits, fig_total),
            "visual_hit_at_5": _rate(fig_visual_hits, fig_total),
            "details": fig_details,
        },
    }
