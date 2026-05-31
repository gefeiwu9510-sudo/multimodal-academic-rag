from pydantic import BaseModel, Field


class TableMeta(BaseModel):
    header_rows: int = 1
    merged_cells: list[dict] = Field(default_factory=list)
    parse_confidence: float = 1.0
    warnings: list[str] = Field(default_factory=list)


class TableJSON(BaseModel):
    label: str
    caption: str = ""
    page: int
    bbox: list[float] = Field(default_factory=list)
    headers: list[list[str]]
    rows: list[list[str]]
    meta: TableMeta = Field(default_factory=TableMeta)
