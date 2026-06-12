from app.services.ingestion.images import _PLACEHOLDER_PNG
from app.services.parsing.base import (
    ParseResult,
    ParsedChunk,
    ParsedFigure,
    ParsedTable,
)


class StubParser:
    """Minimal parser for development until Docling/MinerU spike is complete."""

    def parse(self, pdf_path: str) -> ParseResult:
        return ParseResult(
            title="Untitled",
            chunks=[
                ParsedChunk(
                    section="Introduction",
                    page_start=1,
                    page_end=1,
                    text="We propose a method. Results are shown in Figure 1 and Table 1.",
                )
            ],
            tables=[
                ParsedTable(
                    label="Table 1",
                    caption="Main results",
                    page=2,
                    bbox=[0.1, 0.2, 0.9, 0.5],
                    headers=[["Method", "Score"]],
                    rows=[["Ours", "92.3"]],
                )
            ],
            figures=[
                ParsedFigure(
                    label="Figure 1",
                    caption="Overview of the architecture",
                    page=1,
                    bbox=[0.1, 0.3, 0.8, 0.7],
                    image_bytes=_PLACEHOLDER_PNG,
                )
            ],
            warnings=[],
        )
