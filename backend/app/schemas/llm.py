from enum import Enum

from pydantic import BaseModel, Field


class LLMProvider(str, Enum):
    DEEPSEEK = "deepseek"
    DASHSCOPE = "dashscope"


class Citation(BaseModel):
    ref_id: str
    type: str
    page: int
    label: str | None = None
    section: str | None = None
    paper_id: str | None = None
    paper_title: str | None = None
    bbox: list[float] | None = None
    excerpt: str | None = None


class AnswerJSON(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    figure_ids: list[str] = Field(default_factory=list)
