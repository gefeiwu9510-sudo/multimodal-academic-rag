import io
from unittest.mock import MagicMock, patch


def test_upload_pdf_returns_paper_id_and_pending_status(client):
    mock_storage = MagicMock()
    mock_storage.upload_bytes.return_value = "papers/test.pdf"
    with patch("app.api.papers.get_storage", return_value=mock_storage), patch(
        "app.api.papers.run_indexing"
    ):
        response = client.post(
            "/api/papers/upload",
            files={"file": ("test.pdf", io.BytesIO(b"%PDF-1.4 content"), "application/pdf")},
        )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["status"] == "pending"


def test_upload_non_pdf_rejected(client):
    response = client.post(
        "/api/papers/upload",
        files={"file": ("test.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]
