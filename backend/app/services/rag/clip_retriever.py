"""CPU CLIP page-level visual retrieval for ablation experiments."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import Image

_INDEX_ROOT = Path(__file__).resolve().parents[3] / "data" / "clip_index"
_MODEL_NAME = "openai/clip-vit-base-patch32"

_model = None
_processor = None


def index_dir() -> Path:
    _INDEX_ROOT.mkdir(parents=True, exist_ok=True)
    return _INDEX_ROOT


def index_path(paper_id: str) -> Path:
    return index_dir() / f"{paper_id}.json"


def _lazy_clip():
    global _model, _processor
    if _model is None:
        import torch
        from transformers import CLIPModel, CLIPProcessor

        _processor = CLIPProcessor.from_pretrained(_MODEL_NAME)
        _model = CLIPModel.from_pretrained(_MODEL_NAME)
        _model.eval()
        torch.set_num_threads(4)
    return _model, _processor


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm <= 0:
        return vec
    return [v / norm for v in vec]


def _cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def _pool_features(features):
    import torch

    if isinstance(features, torch.Tensor):
        return features
    pooled = getattr(features, "pooler_output", None)
    if pooled is not None:
        return pooled
    if hasattr(features, "last_hidden_state"):
        return features.last_hidden_state[:, 0, :]
    raise TypeError(f"Unexpected CLIP feature type: {type(features)!r}")


def encode_image(image: Image.Image) -> list[float]:
    import torch

    model, processor = _lazy_clip()
    inputs = processor(images=image.convert("RGB"), return_tensors="pt")
    with torch.no_grad():
        raw = model.get_image_features(pixel_values=inputs["pixel_values"])
        features = _pool_features(raw)
        features = features / features.norm(dim=-1, keepdim=True)
    return _normalize(features[0].tolist())


def encode_text(text: str) -> list[float]:
    import torch

    model, processor = _lazy_clip()
    inputs = processor(text=[text], return_tensors="pt", padding=True, truncation=True)
    with torch.no_grad():
        raw = model.get_text_features(
            input_ids=inputs["input_ids"],
            attention_mask=inputs.get("attention_mask"),
        )
        features = _pool_features(raw)
        features = features / features.norm(dim=-1, keepdim=True)
    return _normalize(features[0].tolist())


def save_page_index(paper_id: str, pages: list[dict]) -> Path:
    path = index_path(paper_id)
    payload = {
        "model": _MODEL_NAME,
        "paper_id": paper_id,
        "pages": pages,
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def load_page_index(paper_id: str) -> list[dict] | None:
    path = index_path(paper_id)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("pages", [])


def search_pages(paper_id: str, query: str, top_k: int = 5) -> list[dict]:
    pages = load_page_index(paper_id)
    if not pages:
        return []
    query_vec = encode_text(query)
    scored = [
        {
            "page": item["page"],
            "score": _cosine(query_vec, item["vector"]),
        }
        for item in pages
    ]
    scored.sort(key=lambda row: -row["score"])
    return scored[:top_k]


def chunks_on_pages(chunks: list[dict], page_nums: set[int]) -> list[dict]:
    if not page_nums:
        return []
    return [c for c in chunks if c.get("page_start") in page_nums]


def figure_labels_on_pages(figures: list, page_nums: set[int]) -> set[str]:
    return {f.label for f in figures if f.page in page_nums}
