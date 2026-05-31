from datetime import datetime

from pydantic import BaseModel


class PaperResponse(BaseModel):
    id: str
    title: str
    status: str
    tags: list[str]
    parse_stats: dict | None
    parse_warnings: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class TagRequest(BaseModel):
    tag: str
