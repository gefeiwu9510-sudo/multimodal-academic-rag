import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.models import Paper, ParseStatus
from app.db.session import get_db
from app.schemas.paper import PaperResponse, TagRequest
from app.services.ingestion.timing import (
    count_pdf_pages,
    estimate_indexing_seconds,
    load_history_sec_per_page,
)
from app.services.ingestion.worker import run_indexing
from app.services.settings.store import get_parser_mode
from app.services.storage.factory import get_storage
from app.services.vector.qdrant import VectorStore

router = APIRouter(prefix="/api/papers", tags=["papers"])


@router.post("/upload", status_code=201)
async def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    content = await file.read()
    paper_id = str(uuid.uuid4())
    oss_key = f"papers/{paper_id}.pdf"
    storage = get_storage()
    storage.upload_bytes(content, oss_key, "application/pdf")

    parser_mode = get_parser_mode()
    page_count = count_pdf_pages(content)
    history = load_history_sec_per_page(db)
    paper = Paper(
        id=paper_id,
        title=file.filename or "Untitled",
        oss_pdf_key=oss_key,
        status=ParseStatus.PENDING,
        parse_stats={
            "indexing_estimated_sec": estimate_indexing_seconds(
                len(content),
                parser_mode,
                page_count=page_count,
                history_sec_per_page=history,
            ),
            "indexing_parser": parser_mode,
            "pdf_pages": page_count or None,
        },
    )
    db.add(paper)
    db.commit()
    background_tasks.add_task(run_indexing, paper_id)
    return {"id": paper_id, "status": "pending"}


@router.get("", response_model=list[PaperResponse])
def list_papers(db: Session = Depends(get_db)):
    return db.query(Paper).order_by(Paper.created_at.desc()).all()


@router.post("/{paper_id}/reindex", status_code=202)
def reindex_paper(
    paper_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    paper.status = ParseStatus.PENDING
    db.commit()
    background_tasks.add_task(run_indexing, paper_id)
    return {"id": paper_id, "status": "pending"}


@router.get("/{paper_id}", response_model=PaperResponse)
def get_paper(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@router.get("/{paper_id}/pdf")
def get_paper_pdf(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    storage = get_storage()
    pdf_bytes = storage.download_bytes(paper.oss_pdf_key)
    return Response(content=pdf_bytes, media_type="application/pdf")


@router.delete("/{paper_id}", status_code=204)
def delete_paper(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    storage = get_storage()
    storage.delete(paper.oss_pdf_key)
    for figure in paper.figures:
        storage.delete(figure.oss_image_key)
        storage.delete(figure.oss_thumb_key)

    VectorStore().delete_by_paper(paper_id)
    db.delete(paper)
    db.commit()


@router.post("/{paper_id}/tags", response_model=PaperResponse)
def add_tag(paper_id: str, body: TagRequest, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    if body.tag not in paper.tags:
        paper.tags = [*paper.tags, body.tag]
        db.commit()
        db.refresh(paper)
    return paper


@router.delete("/{paper_id}/tags/{tag}", response_model=PaperResponse)
def remove_tag(paper_id: str, tag: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    paper.tags = [t for t in paper.tags if t != tag]
    db.commit()
    db.refresh(paper)
    return paper
