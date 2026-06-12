from app.services.table.markdown import _flatten_header


def build_table_embedding_text(table: dict, markdown: str) -> str:
    """Richer text for embedding: label, caption, headers, first rows + markdown."""
    label = table.get("label", "Table")
    caption = (table.get("caption") or "").strip()
    headers = _flatten_header(table.get("headers", []))
    rows = table.get("rows", [])[:4]

    parts = [label]
    if caption:
        parts.append(caption)
    if headers:
        parts.append("columns: " + ", ".join(headers))
    for row in rows:
        parts.append(" | ".join(str(c) for c in row))
    parts.append(markdown[:1500])
    return "\n".join(parts)
