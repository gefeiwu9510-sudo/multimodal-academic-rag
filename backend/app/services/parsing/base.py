from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ParsedChunk:
    section: str | None
    page_start: int
    page_end: int
    text: str
    bbox: list[float] | None = None


@dataclass
class ParsedTable:
    label: str
    caption: str
    page: int
    bbox: list[float]
    headers: list[list[str]]
    rows: list[list[str]]
    meta: dict = field(default_factory=dict)


@dataclass
class ParsedFigure:
    label: str
    caption: str
    page: int
    bbox: list[float]
    image_bytes: bytes


@dataclass
class ParseResult:
    title: str
    chunks: list[ParsedChunk]
    tables: list[ParsedTable]
    figures: list[ParsedFigure]
    warnings: list[str]


class ParserProtocol(Protocol):
    def parse(self, pdf_path: str) -> ParseResult: ...
