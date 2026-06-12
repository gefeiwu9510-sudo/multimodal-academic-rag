import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.models import ChatSession, Figure, Message, Paper, ParseStatus
from app.db.session import get_db
from app.schemas.chat import ChatHistoryResponse, ChatRequest, ChatResponse, FigureThumb, HistoryMessage
from app.services.rag.pipeline import run_rag, run_rag_stream
from app.services.storage.factory import get_storage

router = APIRouter(tags=["chat"])


@router.get("/api/papers/{paper_id}/chat/history", response_model=ChatHistoryResponse)
def get_paper_chat_history(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    session = (
        db.query(ChatSession)
        .filter_by(scope="paper", paper_id=paper_id)
        .order_by(ChatSession.created_at.desc())
        .first()
    )
    if not session:
        return ChatHistoryResponse(session_id=None, messages=[])

    rows = (
        db.query(Message)
        .filter_by(session_id=session.id)
        .order_by(Message.created_at.asc())
        .all()
    )
    messages: list[HistoryMessage] = []
    for row in rows:
        if row.role == "user":
            messages.append(HistoryMessage(role="user", content=row.content))
        else:
            figures = _enrich_figures(db, row.figure_ids or [])
            messages.append(
                HistoryMessage(
                    role="assistant",
                    content=row.content,
                    citations=row.citations or [],
                    figures=figures,
                )
            )
    return ChatHistoryResponse(session_id=session.id, messages=messages)


@router.delete("/api/papers/{paper_id}/chat/history", status_code=204)
def clear_paper_chat_history(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    sessions = db.query(ChatSession).filter_by(scope="paper", paper_id=paper_id).all()
    for session in sessions:
        db.query(Message).filter_by(session_id=session.id).delete()
        db.delete(session)
    db.commit()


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
    result = await run_rag(
        body.message, paper_id=paper_id, library_mode=False, locale=body.locale
    )
    return _persist_and_respond(db, session, result)


@router.post("/api/papers/{paper_id}/chat/stream")
async def paper_chat_stream(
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
    db.commit()
    session_id = session.id

    async def event_stream():
        yield _sse({"type": "status", "phase": "retrieving"})
        final = None
        async for event in run_rag_stream(
            body.message, paper_id=paper_id, library_mode=False, locale=body.locale
        ):
            if event["type"] == "done":
                final = event
                continue
            yield _sse(event)
        if final is None:
            yield _sse({"type": "error", "message": "No response generated"})
            return
        active = db.query(ChatSession).filter_by(id=session_id).first()
        if not active:
            yield _sse({"type": "error", "message": "Session not found"})
            return
        response = _persist_and_respond(db, active, final)
        yield _sse(
            {
                "type": "done",
                "session_id": response.session_id,
                "answer": response.answer,
                "citations": [c.model_dump() for c in response.citations],
                "figure_ids": response.figure_ids,
                "figures": [f.model_dump() for f in response.figures],
            }
        )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/api/library/chat", response_model=ChatResponse)
async def library_chat(body: ChatRequest, db: Session = Depends(get_db)):
    session = _get_or_create_session(db, body.session_id, scope="library", paper_id=None)
    db.add(
        Message(id=str(uuid.uuid4()), session_id=session.id, role="user", content=body.message)
    )
    result = await run_rag(body.message, library_mode=True, locale=body.locale)
    return _persist_and_respond(db, session, result)


def _persist_and_respond(db: Session, session: ChatSession, result: dict) -> ChatResponse:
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


def _sse(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _get_or_create_session(
    db: Session, session_id: str | None, scope: str, paper_id: str | None
) -> ChatSession:
    if session_id:
        session = db.query(ChatSession).filter_by(id=session_id).first()
        if session:
            return session
    if scope == "paper" and paper_id:
        session = (
            db.query(ChatSession)
            .filter_by(scope="paper", paper_id=paper_id)
            .order_by(ChatSession.created_at.desc())
            .first()
        )
        if session:
            return session
    session = ChatSession(id=str(uuid.uuid4()), scope=scope, paper_id=paper_id)
    db.add(session)
    db.flush()
    return session


def _enrich_figures(db: Session, figure_ids: list[str]) -> list[FigureThumb]:
    if not figure_ids:
        return []
    storage = get_storage()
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
