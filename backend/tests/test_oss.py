from unittest.mock import MagicMock, patch

from app.services.storage.oss import OSSStorage


def test_upload_bytes_returns_key():
    storage = OSSStorage()
    mock_bucket = MagicMock()
    with patch.object(storage, "_get_bucket", return_value=mock_bucket):
        key = storage.upload_bytes(b"pdf-content", "papers/abc.pdf", "application/pdf")
    assert key == "papers/abc.pdf"
    mock_bucket.put_object.assert_called_once()
