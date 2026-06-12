from app.services.rag.retrieval_boost import (
    boost_candidates,
    ensure_table_in_top,
    is_table_query,
)


def test_is_table_query_detects_chinese_numeric():
    assert is_table_query("BERT-base 层数和隐藏维度是多少？")
    assert not is_table_query("Transformer 的核心结构是什么？")


def test_boost_candidates_promotes_table_on_numeric_query():
    candidates = [
        {"id": "t1", "type": "table", "text": "[Table 3] params", "score": 0.5},
        {"id": "c1", "type": "text", "text": "intro", "score": 0.9},
    ]
    boosted = boost_candidates("层数是多少", candidates)
    assert boosted[0]["id"] == "t1"


def test_ensure_table_in_top_injects_table():
    ranked = [{"id": "c1", "type": "text", "text": "x", "score": 1.0}]
    pool = [
        {"id": "t1", "type": "table", "text": "[Table 3]", "score": 0.4},
        *ranked,
    ]
    out = ensure_table_in_top("Table 3 参数", ranked, pool)
    assert any(c["type"] == "table" for c in out)
