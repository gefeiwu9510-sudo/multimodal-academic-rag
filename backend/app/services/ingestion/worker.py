import asyncio
import uuid
from datetime import datetime, timezone

from qdrant_client.models import PointStruct

from app.config import settings
from app.db.models import Chunk, ChunkType, Figure, ParseStatus, Paper
from app.db.session import SessionLocal
from app.services.embedding.siliconflow import embed_texts
from app.services.labels.extract import extract_mentioned_labels
from app.services.parsing.docling_parser import DoclingParser
from app.services.parsing.mineru_parser import MinerUParser
from app.services.ingestion.images import is_valid_image, prepare_figure_images
from app.services.ingestion.timing import (
    count_pdf_pages,
    estimate_after_parse,
    estimate_indexing_seconds,
    load_history_sec_per_page,
)
from app.services.parsing.pdf_metadata import extract_pdf_metadata, format_paper_title
from app.services.parsing.status import resolve_parse_status
from app.services.parsing.stub_parser import StubParser
from app.services.settings.store import get_parser_mode
from app.services.storage.factory import get_storage
from app.services.table.embedding_text import build_table_embedding_text
from app.services.table.markdown import table_to_markdown
from app.services.vector.qdrant import VectorStore


def get_parser():
    mode = get_parser_mode()
    if mode == "docling":
        return DoclingParser()
    if mode == "mineru":
        return MinerUParser()
    if mode == "stub":
        return StubParser()
    raise ValueError(f"Unknown parser: {mode}")


def _clear_paper_index(db, paper: Paper, storage) -> None:
    for figure in list(paper.figures):
        storage.delete(figure.oss_image_key)
        storage.delete(figure.oss_thumb_key)
        db.delete(figure)
    for chunk in list(paper.chunks):
        db.delete(chunk)
    VectorStore().delete_by_paper(paper.id)
    db.commit()


def run_indexing(paper_id: str):
    db = SessionLocal()
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        db.close()
        return

    storage = get_storage()
    _clear_paper_index(db, paper, storage)

    started_at = datetime.now(timezone.utc)
    stats = dict(paper.parse_stats or {})
    stats["indexing_started_at"] = started_at.isoformat()
    stats.pop("indexing_completed_at", None)
    stats.pop("indexing_duration_sec", None)
    paper.parse_stats = stats
    paper.status = ParseStatus.PROCESSING
    db.commit()

    try:
        pdf_bytes = storage.download_bytes(paper.oss_pdf_key)
        parser_mode = get_parser_mode()
        page_count = count_pdf_pages(pdf_bytes)
        history = load_history_sec_per_page(db, exclude_paper_id=paper_id)
        stats["indexing_parser"] = parser_mode
        stats["indexing_estimated_sec"] = estimate_indexing_seconds(
            len(pdf_bytes),
            parser_mode,
            page_count=page_count,
            history_sec_per_page=history,
        )
        if page_count:
            stats["pdf_pages"] = page_count
        paper.parse_stats = stats
        db.commit()
        tmp_path = _write_temp_pdf(pdf_bytes, paper_id)
        try:
            result = get_parser().parse(tmp_path)
        finally:
            _remove_temp_pdf(tmp_path)

        pdf_meta = extract_pdf_metadata(pdf_bytes)
        parsed_title = (result.title or "").strip()
        if parsed_title.startswith("multimode-") or parsed_title == "Untitled":
            parsed_title = ""
        paper.title = format_paper_title(
            year=pdf_meta.get("year"),
            authors=pdf_meta.get("authors"),
            title=parsed_title or pdf_meta.get("title"),
            fallback=paper.title,
        )

        elapsed = max(1, int((datetime.now(timezone.utc) - started_at).total_seconds()))
        stats["indexing_estimated_sec"] = estimate_after_parse(
            elapsed,
            chunk_count=len(result.chunks) + len(result.tables),
            figure_count=len(result.figures),
            parser=parser_mode,
        )
        paper.parse_stats = stats
        db.commit()

        chunk_records: list[Chunk] = []
        for parsed_chunk in result.chunks:
            structured = (
                {"bbox": parsed_chunk.bbox} if parsed_chunk.bbox else None
            )
            chunk = Chunk(
                id=str(uuid.uuid4()),
                paper_id=paper_id,
                type=ChunkType.TEXT,
                section=parsed_chunk.section,
                page_start=parsed_chunk.page_start,
                page_end=parsed_chunk.page_end,
                text=parsed_chunk.text,
                structured=structured,
                embedding_text=parsed_chunk.text,
                mentioned_labels=extract_mentioned_labels(parsed_chunk.text),
            )
            db.add(chunk)
            chunk_records.append(chunk)

        for parsed_table in result.tables:
            structured = {
                "label": parsed_table.label,
                "caption": parsed_table.caption,
                "page": parsed_table.page,
                "bbox": parsed_table.bbox,
                "headers": parsed_table.headers,
                "rows": parsed_table.rows,
                "meta": parsed_table.meta,
            }
            markdown = table_to_markdown(structured)
            chunk = Chunk(
                id=str(uuid.uuid4()),
                paper_id=paper_id,
                type=ChunkType.TABLE,
                section=None,
                page_start=parsed_table.page,
                page_end=parsed_table.page,
                text=markdown,
                structured=structured,
                embedding_text=build_table_embedding_text(structured, markdown),
                mentioned_labels=[parsed_table.label],
            )
            db.add(chunk)
            chunk_records.append(chunk)

        for parsed_figure in result.figures:
            if not is_valid_image(parsed_figure.image_bytes):
                continue
            safe_label = parsed_figure.label.replace(" ", "_")
            img_key = f"figures/{paper_id}/{safe_label}.png"
            thumb_key = f"figures/{paper_id}/{safe_label}_thumb.png"
            full_bytes, thumb_bytes = prepare_figure_images(parsed_figure.image_bytes)
            storage.upload_bytes(full_bytes, img_key, "image/png")
            storage.upload_bytes(thumb_bytes, thumb_key, "image/png")
            db.add(
                Figure(
                    id=str(uuid.uuid4()),
                    paper_id=paper_id,
                    label=parsed_figure.label,
                    caption=parsed_figure.caption,
                    page=parsed_figure.page,
                    bbox=parsed_figure.bbox,
                    oss_image_key=img_key,
                    oss_thumb_key=thumb_key,
                )
            )

        db.commit()

        if chunk_records:
            vectors = asyncio.run(embed_texts([c.embedding_text for c in chunk_records]))
            points = [
                PointStruct(
                    id=c.id,
                    vector=v,
                    payload={
                        "chunk_id": c.id,
                        "paper_id": paper_id,
                        "type": c.type.value,
                    },
                )
                for c, v in zip(chunk_records, vectors)
            ]
            VectorStore().upsert(points)

        completed_at = datetime.now(timezone.utc)
        duration_sec = max(1, int((completed_at - started_at).total_seconds()))
        paper.parse_stats = {
            **stats,
            "chunks": len(result.chunks),
            "tables": len(result.tables),
            "figures": len(result.figures),
            "indexing_completed_at": completed_at.isoformat(),
            "indexing_duration_sec": duration_sec,
        }
        paper.parse_warnings = result.warnings
        paper.status = resolve_parse_status(result.warnings)
        db.commit()
        if parser_mode == "mineru":
            _cleanup_mineru_parse_dir(paper_id)
    except Exception:
        paper.status = ParseStatus.FAILED
        db.commit()
        raise
    finally:
        db.close()


def _write_temp_pdf(pdf_bytes: bytes, paper_id: str) -> str:
    import tempfile
    from pathlib import Path

    path = Path(tempfile.gettempdir()) / f"multimode-{paper_id}.pdf"
    path.write_bytes(pdf_bytes)
    return str(path)


def _remove_temp_pdf(path: str) -> None:
    from pathlib import Path

    try:
        Path(path).unlink(missing_ok=True)
    except OSError:
        pass


def _cleanup_mineru_parse_dir(paper_id: str) -> None:
    import shutil

    from app.services.parsing.mineru_backend import MINERU_OUT

    out_dir = MINERU_OUT / f"multimode-{paper_id}"
    if out_dir.is_dir():
        shutil.rmtree(out_dir, ignore_errors=True)
