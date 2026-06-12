from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(prefix="/api/storage", tags=["storage"])

_ROOT = Path(__file__).resolve().parents[2] / "data" / "local_storage"


@router.get("/{key:path}")
def get_local_file(key: str):
    path = (_ROOT / key).resolve()
    if not str(path).startswith(str(_ROOT.resolve())):
        raise HTTPException(status_code=400, detail="Invalid key")
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    media = "application/octet-stream"
    if key.endswith(".png"):
        media = "image/png"
    elif key.endswith((".jpg", ".jpeg")):
        media = "image/jpeg"
    elif key.endswith(".webp"):
        media = "image/webp"
    elif key.endswith(".pdf"):
        media = "application/pdf"
    return FileResponse(path, media_type=media)
