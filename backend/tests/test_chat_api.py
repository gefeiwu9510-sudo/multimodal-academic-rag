import uuid
from unittest.mock import AsyncMock, patch

from app.db.models import Paper, ParseStatus


def test_paper_chat_returns_answer(client, db_session):
    paper_id = str(uuid.uuid4())
    db_session.add(
        Paper(
            id=paper_id,
            title="Test",
            oss_pdf_key="k",
            status=ParseStatus.READY,
        )
    )
    db_session.commit()

    mock_result = {
        "answer": "42",
        "citations": [],
        "figure_ids": [],
        "retrieval_snapshot": {"chunk_ids": [], "chunk_scores": [], "figure_ids": []},
    }
    with patch("app.api.chat.run_rag", new=AsyncMock(return_value=mock_result)), patch(
        "app.api.chat.get_storage"
    ):
        response = client.post(
            f"/api/papers/{paper_id}/chat", json={"message": "What is the result?"}
        )
    assert response.status_code == 200
    assert response.json()["answer"] == "42"
