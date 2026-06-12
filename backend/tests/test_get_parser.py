from unittest.mock import patch

from app.services.ingestion.worker import get_parser
from app.services.parsing.docling_parser import DoclingParser
from app.services.parsing.mineru_parser import MinerUParser
from app.services.parsing.stub_parser import StubParser


def test_get_parser_mineru():
    with patch("app.services.ingestion.worker.get_parser_mode", return_value="mineru"):
        assert isinstance(get_parser(), MinerUParser)


def test_get_parser_docling():
    with patch("app.services.ingestion.worker.get_parser_mode", return_value="docling"):
        assert isinstance(get_parser(), DoclingParser)


def test_get_parser_stub():
    with patch("app.services.ingestion.worker.get_parser_mode", return_value="stub"):
        assert isinstance(get_parser(), StubParser)
