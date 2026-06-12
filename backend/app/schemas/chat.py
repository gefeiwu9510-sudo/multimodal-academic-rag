from pydantic import BaseModel

from app.schemas.llm import Citation


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None
    locale: str = "zh"


class FigureThumb(BaseModel):
    id: str
    label: str
    page: int
    bbox: list[float]
    thumb_url: str


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    citations: list[Citation]
    figure_ids: list[str]
    figures: list[FigureThumb]


class HistoryMessage(BaseModel):
    role: str
    content: str
    citations: list[Citation] = []
    figures: list[FigureThumb] = []


class ChatHistoryResponse(BaseModel):
    session_id: str | None
    messages: list[HistoryMessage]
