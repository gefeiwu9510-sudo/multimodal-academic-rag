import re

MAX_FIGURES = 5

_FIG_QUERY_RE = re.compile(
    r"(?:figure|fig\.?|图)\s*(\d+)",
    re.IGNORECASE,
)
_FIGURE_INTENT_RE = re.compile(
    r"图|figure|fig\.?|示意图|架构|可视化|heatmap|diagram|illustration",
    re.IGNORECASE,
)
_ZH_STOP = frozenset(
    {"哪个", "什么", "如何", "是否", "论文", "结构", "描述", "在哪", "一张", "哪张"}
)
_TOPIC_PATTERNS: list[tuple[re.Pattern[str], list[str]]] = [
    (re.compile(r"多头|multi.?head", re.I), ["multi-head", "multi head", "attention"]),
    (re.compile(r"残差|residual", re.I), ["residual", "skip connection"]),
    (re.compile(r"对比学习|contrastive", re.I), ["contrastive", "image-text"]),
    (re.compile(r"patch|切分", re.I), ["patch", "16x16"]),
    (re.compile(r"vae|变分", re.I), ["variational", "auto-encoder", "latent"]),
    (re.compile(r"对齐|attention.*可视化|heatmap", re.I), ["alignment", "heatmap", "attention"]),
    (re.compile(r"规模|scaling", re.I), ["scaling", "model size", "performance"]),
]


def _figure_number(label: str) -> str | None:
    match = re.search(r"(\d+)", label)
    return match.group(1) if match else None


def _norm_label(label: str) -> str:
    num = _figure_number(label)
    return f"figure{num}" if num else label.lower().replace(" ", "")


def _query_figure_numbers(query: str) -> set[str]:
    return {m.group(1) for m in _FIG_QUERY_RE.finditer(query)}


def _query_content_words(query: str) -> list[str]:
    words: list[str] = []
    for seq in re.findall(r"[\u4e00-\u9fff]{2,}", query):
        if seq not in _ZH_STOP:
            words.append(seq)
    words.extend(w.lower() for w in re.findall(r"[a-zA-Z]{3,}", query))
    return words


def _topic_terms(query: str) -> list[str]:
    terms: list[str] = []
    for pattern, aliases in _TOPIC_PATTERNS:
        if pattern.search(query):
            terms.extend(aliases)
    return terms


def _caption_match_score(query: str, caption: str) -> float:
    if not caption:
        return 0.0
    cap = caption.lower()
    words = _query_content_words(query) + _topic_terms(query)
    if not words:
        return 0.0
    hits = sum(1 for w in words if w in cap or w.lower() in cap)
    return hits * 1.8


def link_figures(chunks: list[dict], figures: list, query: str, top_k: int = MAX_FIGURES) -> list:
    """Return figures explicitly referenced by retrieval chunks or the user query."""
    if not figures or not chunks:
        return []

    labels: set[str] = set()
    norm_labels: set[str] = set()
    mentioned_nums: set[str] = set()
    paper_ids: set[str] = set()
    for chunk in chunks:
        paper_ids.add(chunk["paper_id"])
        for label in chunk.get("mentioned_labels", []):
            labels.add(label)
            norm_labels.add(_norm_label(label))
            num = _figure_number(label)
            if num:
                mentioned_nums.add(num)

    query_nums = _query_figure_numbers(query)
    figure_intent = bool(_FIGURE_INTENT_RE.search(query))
    query_words = _query_content_words(query)

    scored: list[tuple[float, object]] = []
    for figure in figures:
        if figure.paper_id not in paper_ids:
            continue

        score = 0.0
        fig_num = _figure_number(figure.label)
        fig_norm = _norm_label(figure.label)

        if figure.label in labels or fig_norm in norm_labels:
            score += 10.0
        if fig_num and fig_num in mentioned_nums:
            score += 10.0
        if fig_num and fig_num in query_nums:
            score += 14.0

        cap_score = _caption_match_score(query, figure.caption or "")
        if cap_score > 0:
            score += cap_score
        elif figure.caption and query_words:
            if any(word in figure.caption.lower() for word in query_words):
                score += 1.5

        if score <= 0 and figure_intent:
            cap_only = _caption_match_score(query, figure.caption or "")
            if cap_only >= 3.6:
                score = cap_only

        if score > 0:
            scored.append((score, figure))

    scored.sort(key=lambda item: (-item[0], item[1].page))
    seen: set[str] = set()
    result = []
    for _, figure in scored:
        if figure.id in seen:
            continue
        seen.add(figure.id)
        result.append(figure)
        if len(result) >= top_k:
            break
    return result
