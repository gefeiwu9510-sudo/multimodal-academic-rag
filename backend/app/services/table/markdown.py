def _flatten_header(headers: list[list[str]]) -> list[str]:
    if not headers:
        return []
    if len(headers) == 1:
        return headers[0]
    top, bottom = headers[0], headers[1]
    result = []
    bi = 0
    for cell in top:
        if cell:
            sub = bottom[bi] if bi < len(bottom) else ""
            result.append(f"{cell} {sub}".strip() if sub else cell)
            bi += 1
        else:
            sub = bottom[bi] if bi < len(bottom) else ""
            result.append(sub)
            bi += 1
    return result


def table_to_markdown(table: dict) -> str:
    label = table.get("label", "Table")
    page = table.get("page", "?")
    caption = table.get("caption", "")
    headers = _flatten_header(table.get("headers", []))
    rows = table.get("rows", [])

    lines = [f"[{label}, p.{page}] {caption}".strip(), ""]
    if headers:
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)
