from pathlib import Path

from app.config import settings

_LOCAL_ROOT = Path(__file__).resolve().parents[3] / "data" / "local_storage"


class LocalStorage:
    """Dev fallback when OSS credentials are not configured."""

    def __init__(self) -> None:
        _LOCAL_ROOT.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = _LOCAL_ROOT / key
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def upload_bytes(self, data: bytes, key: str, content_type: str) -> str:
        self._path(key).write_bytes(data)
        return key

    def download_bytes(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        path = self._path(key)
        if path.exists():
            path.unlink()

    def signed_url(self, key: str, expires: int = 3600) -> str:
        return f"/api/storage/{key}"
