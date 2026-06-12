import uuid
from unittest.mock import AsyncMock, patch

from app.db.models import Paper, ParseStatus
from app.services.ingestion.worker import run_indexing


def test_run_indexing_sets_ready_status(db_session):
    paper_id = str(uuid.uuid4())
    db_session.add(
        Paper(
            id=paper_id,
            title="T",
            oss_pdf_key="papers/t.pdf",
            status=ParseStatus.PENDING,
        )
    )
    db_session.commit()

    with patch("app.services.ingestion.worker.SessionLocal") as session_local, patch(
        "app.services.ingestion.worker.get_storage"
    ) as oss_cls, patch(
        "app.services.ingestion.worker.embed_texts",
        new=AsyncMock(return_value=[[0.1] * 1024, [0.2] * 1024, [0.3] * 1024]),
    ), patch(
        "app.services.ingestion.worker.VectorStore"
    ) as vector_cls, patch(
        "app.services.ingestion.worker.get_parser"
    ) as get_parser:
        from app.services.parsing.stub_parser import StubParser

        session_local.return_value = db_session
        oss_cls.return_value.download_bytes.return_value = b"%PDF"
        get_parser.return_value = StubParser()

        run_indexing(paper_id)

    paper = db_session.query(Paper).filter_by(id=paper_id).one()
    assert paper.status == ParseStatus.READY
    assert len(paper.chunks) == 2
    assert len(paper.figures) == 1
    vector_cls.return_value.upsert.assert_called_once()
