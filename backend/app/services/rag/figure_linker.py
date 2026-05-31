MAX_FIGURES = 5


def link_figures(chunks: list[dict], figures: list, query: str, top_k: int = MAX_FIGURES) -> list:
    labels: set[str] = set()
    paper_ids: set[str] = set()
    for chunk in chunks:
        paper_ids.add(chunk["paper_id"])
        labels.update(chunk.get("mentioned_labels", []))
    figure_labels = {label for label in labels if label.lower().startswith("figure")}

    query_words = [w.lower() for w in query.split()[:5]]
    scored: list[tuple[float, object]] = []
    for figure in figures:
        if figure.paper_id not in paper_ids:
            continue
        score = 0.0
        if figure.label in figure_labels:
            score += 10.0
        if figure.caption and any(word in figure.caption.lower() for word in query_words):
            score += 1.0
        if score > 0:
            scored.append((score, figure))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [figure for _, figure in scored[:top_k]]
