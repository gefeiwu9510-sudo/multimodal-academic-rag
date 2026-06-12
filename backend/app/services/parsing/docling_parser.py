from app.services.parsing.base import ParseResult
from app.services.parsing.docling_backend import parse_with_docling


class DoclingParser:
    def parse(self, pdf_path: str) -> ParseResult:
        return parse_with_docling(pdf_path)
