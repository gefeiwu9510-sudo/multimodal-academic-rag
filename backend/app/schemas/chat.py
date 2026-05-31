from pydantic import BaseModel

from app.schemas.llm import Citation


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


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
