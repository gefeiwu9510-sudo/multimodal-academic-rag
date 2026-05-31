from app.services.parsing.base import ParseResult
from app.services.parsing.stub_parser import StubParser


class DoclingParser:
    def parse(self, pdf_path: str) -> ParseResult:
        # Replace with Docling integration after parser spike.
        return StubParser().parse(pdf_path)
