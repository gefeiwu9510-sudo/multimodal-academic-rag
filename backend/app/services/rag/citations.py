import re

from app.db.models import Figure
from app.services.parsing.bbox import is_usable_highlight_bbox


def _norm_label(label: str) -> str:
    return re.sub(r"[^a-z0-9]", "", label.lower())


def usable_bbox(bbox: list[float] | None) -> list[float] | None:
    if not is_usable_highlight_bbox(bbox):
        return None
    return bbox


def find_figure_for_citation(
    citation_label: str | None,
    mentioned_labels: list[str] | None,
    figures: list[Figure],
) -> Figure | None:
    by_norm = {_norm_label(f.label): f for f in figures}
    candidates: list[str] = []
    if citation_label:
        candidates.append(citation_label)
    if mentioned_labels:
        candidates.extend(mentioned_labels)

    for raw in candidates:
        norm = _norm_label(raw)
        if norm in by_norm:
            return by_norm[norm]
        for figure in figures:
            fig_norm = _norm_label(figure.label)
            if norm == fig_norm:
                return figure
    return None


def enrich_citation(
    citation,
    chunk: dict | None,
    figures: list[Figure],
    paper=None,
    library_mode: bool = False,
) -> dict:
    cit = citation.model_dump()
    figure_by_id = {f.id: f for f in figures}

    if chunk:
        cit["page"] = chunk["page_start"]
        cit["type"] = chunk["type"]
        if chunk.get("section"):
            cit["section"] = chunk["section"]
        structured = chunk.get("structured") or {}
        if chunk["type"] == "text":
            bbox = usable_bbox(structured.get("bbox"))
            if bbox:
                cit["bbox"] = bbox
            if chunk.get("text"):
                cit["excerpt"] = str(chunk["text"])[:160].strip()
            elif chunk.get("mentioned_labels"):
                figure = find_figure_for_citation(
                    None, chunk.get("mentioned_labels"), figures
                )
                if figure:
                    fig_bbox = usable_bbox(figure.bbox)
                    if fig_bbox:
                        cit["bbox"] = fig_bbox
        elif chunk["type"] == "table":
            bbox = usable_bbox(structured.get("bbox"))
            if bbox:
                cit["bbox"] = bbox
            if structured.get("label"):
                cit["label"] = structured["label"]
        if library_mode and paper is not None:
            cit["paper_id"] = chunk["paper_id"]
            cit["paper_title"] = paper.title

    if citation.type == "figure":
        figure = None
        if chunk:
            figure = find_figure_for_citation(
                cit.get("label"),
                chunk.get("mentioned_labels"),
                figures,
            )
        if figure is None:
            figure = figure_by_id.get(citation.ref_id)
        if figure is None:
            figure = find_figure_for_citation(citation.label, None, figures)
        if figure:
            bbox = usable_bbox(figure.bbox)
            cit["page"] = figure.page
            cit["label"] = figure.label
            cit["type"] = "figure"
            if bbox:
                cit["bbox"] = bbox

    return cit
