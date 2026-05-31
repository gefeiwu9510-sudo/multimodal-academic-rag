from app.services.table.markdown import table_to_markdown


def test_table_to_markdown_renders_headers_and_rows():
    table = {
        "label": "Table 2",
        "caption": "Comparison with baselines",
        "page": 6,
        "headers": [["Method", "BLEU"], ["", "En-De"]],
        "rows": [["Transformer", "27.3"], ["ConvS2S", "25.2"]],
    }
    md = table_to_markdown(table)
    assert "[Table 2, p.6]" in md
    assert "Comparison with baselines" in md
    assert "| Method | BLEU En-De |" in md
    assert "| Transformer | 27.3 |" in md
