from app.services.parsing.base import ParseResult
from app.services.parsing.mineru_backend import parse_with_mineru


class MinerUParser:
    def parse(self, pdf_path: str) -> ParseResult:
        return parse_with_mineru(pdf_path)
