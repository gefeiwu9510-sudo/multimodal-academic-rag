"""Pre-rerank candidate boosting: tables, sections, lexical overlap."""

from __future__ import annotations

import re

_TABLE_QUERY_RE = re.compile(
    r"表|table|数值|多少|参数|准确率|accuracy|维度|层数|steps|bleu|million|percent|参数",
    re.IGNORECASE,
)
_FIGURE_QUERY_RE = re.compile(r"图|figure|fig\.?|示意图|架构|可视化", re.IGNORECASE)
_SECTION_HINTS: dict[str, re.Pattern[str]] = {
    "methods": re.compile(r"方法|结构|架构|model|architecture|approach", re.IGNORECASE),
    "results": re.compile(
        r"结果|性能|准确率|accuracy|bleu|score|performance|实验", re.IGNORECASE
    ),
}


def is_table_query(query: str) -> bool:
    return bool(_TABLE_QUERY_RE.search(query))


def _tokenize(query: str) -> set[str]:
    tokens: set[str] = set()
    for word in re.findall(r"[a-zA-Z]{3,}", query.lower()):
        tokens.add(word)
    for seq in re.findall(r"[\u4e00-\u9fff]{2,}", query):
        if seq not in {"哪个", "什么", "如何", "是否", "论文", "结构"}:
            tokens.add(seq)
    return tokens


def _lexical_overlap(query: str, text: str) -> float:
    tokens = _tokenize(query)
    if not tokens:
        return 0.0
    lower = (text or "").lower()
    hits = sum(1 for t in tokens if t in lower or t.lower() in lower)
    return hits / len(tokens)


def _section_boost(query: str, section: str | None) -> float:
    if not section:
        return 0.0
    sec = section.lower()
    boost = 0.0
    for pattern in _SECTION_HINTS.values():
        if pattern.search(query):
            boost = max(boost, 0.15)
    if "method" in sec or "approach" in sec:
        if _SECTION_HINTS["methods"].search(query):
            boost += 0.2
    if "result" in sec or "experiment" in sec:
        if _SECTION_HINTS["results"].search(query):
            boost += 0.2
    return boost


def boost_score(query: str, chunk: dict) -> float:
    base = float(chunk.get("score") or 0.0)
    text = chunk.get("text") or ""
    bonus = _lexical_overlap(query, text) * 0.12
    bonus += _section_boost(query, chunk.get("section"))

    if chunk.get("type") == "table":
        if is_table_query(query):
            bonus += 0.35
        if _TABLE_QUERY_RE.search(text):
            bonus += 0.1
    elif chunk.get("type") == "text" and _FIGURE_QUERY_RE.search(query):
        labels = chunk.get("mentioned_labels") or []
        if any(lbl.lower().startswith("figure") or lbl.startswith("图") for lbl in labels):
            bonus += 0.15

    return base + bonus


def boost_candidates(query: str, candidates: list[dict]) -> list[dict]:
    if not candidates:
        return []
    scored = [{**c, "boost_score": boost_score(query, c)} for c in candidates]
    scored.sort(key=lambda row: -row["boost_score"])
    return scored


def ensure_table_in_top(query: str, ranked: list[dict], pool: list[dict]) -> list[dict]:
    """Reserve one rerank slot for a table chunk on numeric/table questions."""
    if not is_table_query(query) or not ranked:
        return ranked
    if any(c.get("type") == "table" for c in ranked):
        return ranked
    tables = [c for c in pool if c.get("type") == "table"]
    if not tables:
        return ranked
    best_table = max(tables, key=lambda c: boost_score(query, c))
    return [best_table] + ranked[:-1]
