from app.services.labels.extract import extract_mentioned_labels


def test_extract_figure_and_table_labels():
    text = "Results in Figure 3 and Table 2 show improvement. See Fig. 4."
    labels = extract_mentioned_labels(text)
    assert "Figure 3" in labels
    assert "Table 2" in labels
    assert "Figure 4" in labels
