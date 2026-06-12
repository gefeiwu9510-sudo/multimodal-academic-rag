from app.services.table.embedding_text import build_table_embedding_text


def test_build_table_embedding_text_includes_headers_and_rows():
    table = {
        "label": "Table 3",
        "caption": "Model sizes",
        "headers": [["Model", "Layers"]],
        "rows": [["Base", "12"]],
    }
    md = "[Table 3, p.8] Model sizes"
    text = build_table_embedding_text(table, md)
    assert "Table 3" in text
    assert "columns: Model, Layers" in text
    assert "Base" in text
    assert md in text
