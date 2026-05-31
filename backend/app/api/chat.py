import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import ChatSession, Figure, Message, Paper, ParseStatus
from app.db.session import get_db
from app.schemas.chat import ChatRequest, ChatResponse, FigureThumb
from app.services.rag.pipeline import run_rag
from app.services.storage.oss import OSSStorage

router = APIRouter(tags=["chat"])


@router.post("/api/papers/{paper_id}/chat", response_model=ChatResponse)
async def paper_chat(
    paper_id: str, body: ChatRequest, db: Session = Depends(get_db)
):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    if paper.status not in (ParseStatus.READY, ParseStatus.PARTIAL):
        raise HTTPException(status_code=409, detail="Paper is not ready for Q&A")

    session = _get_or_create_session(db, body.session_id, scope="paper", paper_id=paper_id)
    db.add(
        Message(id=str(uuid.uuid4()), session_id=session.id, role="user", content=body.message)
    )
    result = await run_rag(body.message, paper_id=paper_id, library_mode=False)
    figures = _enrich_figures(db, result["figure_ids"])
    db.add(
        Message(
            id=str(uuid.uuid4()),
            session_id=session.id,
            role="assistant",
            content=result["answer"],
            citations=result["citations"],
            figure_ids=result["figure_ids"],
            retrieval_snapshot=result["retrieval_snapshot"],
        )
    )
    db.commit()
    return ChatResponse(
        session_id=session.id,
        answer=result["answer"],
        citations=result["citations"],
        figure_ids=result["figure_ids"],
        figures=figures,
    )


@router.post("/api/library/chat", response_model=ChatResponse)
async def library_chat(body: ChatRequest, db: Session = Depends(get_db)):
    session = _get_or_create_session(db, body.session_id, scope="library", paper_id=None)
    db.add(
        Message(id=str(uuid.uuid4()), session_id=session.id, role="user", content=body.message)
    )
    result = await run_rag(body.message, library_mode=True)
    figures = _enrich_figures(db, result["figure_ids"])
    db.add(
        Message(
            id=str(uuid.uuid4()),
            session_id=session.id,
            role="assistant",
            content=result["answer"],
            citations=result["citations"],
            figure_ids=result["figure_ids"],
            retrieval_snapshot=result["retrieval_snapshot"],
        )
    )
    db.commit()
    return ChatResponse(
        session_id=session.id,
        answer=result["answer"],
        citations=result["citations"],
        figure_ids=result["figure_ids"],
        figures=figures,
    )


def _get_or_create_session(
    db: Session, session_id: str | None, scope: str, paper_id: str | None
) -> ChatSession:
    if session_id:
        session = db.query(ChatSession).filter_by(id=session_id).first()
        if session:
            return session
    session = ChatSession(id=str(uuid.uuid4()), scope=scope, paper_id=paper_id)
    db.add(session)
    db.flush()
    return session


def _enrich_figures(db: Session, figure_ids: list[str]) -> list[FigureThumb]:
    if not figure_ids:
        return []
    storage = OSSStorage()
    figures = db.query(Figure).filter(Figure.id.in_(figure_ids)).all()
    return [
        FigureThumb(
            id=figure.id,
            label=figure.label,
            page=figure.page,
            bbox=figure.bbox,
            thumb_url=storage.signed_url(figure.oss_thumb_key),
        )
        for figure in figures
    ]
