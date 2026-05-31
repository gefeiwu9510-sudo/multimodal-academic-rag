import asyncio
import uuid

from qdrant_client.models import PointStruct

from app.config import settings
from app.db.models import Chunk, ChunkType, Figure, ParseStatus, Paper
from app.db.session import SessionLocal
from app.services.embedding.siliconflow import embed_texts
from app.services.labels.extract import extract_mentioned_labels
from app.services.parsing.docling_parser import DoclingParser
from app.services.parsing.stub_parser import StubParser
from app.services.storage.oss import OSSStorage
from app.services.table.markdown import table_to_markdown
from app.services.vector.qdrant import VectorStore


def get_parser():
    if settings.parser == "docling":
        return DoclingParser()
    if settings.parser == "stub":
        return StubParser()
    raise ValueError(f"Unknown parser: {settings.parser}")


def run_indexing(paper_id: str):
    db = SessionLocal()
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        db.close()
        return

    paper.status = ParseStatus.PROCESSING
    db.commit()

    try:
        storage = OSSStorage()
        pdf_bytes = storage.download_bytes(paper.oss_pdf_key)
        tmp_path = _write_temp_pdf(pdf_bytes)
        result = get_parser().parse(tmp_path)

        if result.title and result.title != "Untitled":
            paper.title = result.title

        chunk_records: list[Chunk] = []
        for parsed_chunk in result.chunks:
            chunk = Chunk(
                id=str(uuid.uuid4()),
                paper_id=paper_id,
                type=ChunkType.TEXT,
                section=parsed_chunk.section,
                page_start=parsed_chunk.page_start,
                page_end=parsed_chunk.page_end,
                text=parsed_chunk.text,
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
                embedding_text=markdown,
                mentioned_labels=[parsed_table.label],
            )
            db.add(chunk)
            chunk_records.append(chunk)

        for parsed_figure in result.figures:
            safe_label = parsed_figure.label.replace(" ", "_")
            img_key = f"figures/{paper_id}/{safe_label}.png"
            thumb_key = f"figures/{paper_id}/{safe_label}_thumb.png"
            storage.upload_bytes(parsed_figure.image_bytes, img_key, "image/png")
            storage.upload_bytes(parsed_figure.image_bytes, thumb_key, "image/png")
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

        paper.parse_stats = {
            "chunks": len(result.chunks),
            "tables": len(result.tables),
            "figures": len(result.figures),
        }
        paper.parse_warnings = result.warnings
        paper.status = ParseStatus.PARTIAL if result.warnings else ParseStatus.READY
        db.commit()
    except Exception:
        paper.status = ParseStatus.FAILED
        db.commit()
        raise
    finally:
        db.close()


def _write_temp_pdf(pdf_bytes: bytes) -> str:
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as handle:
        handle.write(pdf_bytes)
        return handle.name
