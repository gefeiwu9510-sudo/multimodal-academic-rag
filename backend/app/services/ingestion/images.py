"""Validate and prepare figure image bytes for storage."""

from __future__ import annotations

# Valid 1×1 PNG used when MinerU image extraction fails.
_PLACEHOLDER_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
    b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def is_valid_image(data: bytes) -> bool:
    if len(data) < 32:
        return False
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return b"IEND" in data
    if data.startswith(b"\xff\xd8\xff"):
        return True
    if data.startswith(b"GIF8"):
        return True
    return False


def prepare_figure_images(data: bytes) -> tuple[bytes, bytes]:
    """Return (full_image, thumbnail) bytes; thumbnail is a downscaled PNG when possible."""
    if not is_valid_image(data):
        data = _PLACEHOLDER_PNG

    try:
        from io import BytesIO

        from PIL import Image

        img = Image.open(BytesIO(data)).convert("RGB")
        full_buf = BytesIO()
        img.save(full_buf, format="PNG")
        full = full_buf.getvalue()

        thumb = img.copy()
        thumb.thumbnail((160, 160))
        thumb_buf = BytesIO()
        thumb.save(thumb_buf, format="PNG")
        return full, thumb_buf.getvalue()
    except Exception:
        return data, data
