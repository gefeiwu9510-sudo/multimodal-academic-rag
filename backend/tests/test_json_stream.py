from app.services.rag.json_stream import extract_answer_text


def test_extract_answer_text_partial_json():
    buf = '{"answer": "Hello wor'
    assert extract_answer_text(buf) == "Hello wor"


def test_extract_answer_text_complete_json():
    buf = '{"answer": "Done", "citations": []}'
    assert extract_answer_text(buf) == "Done"
