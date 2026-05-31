import uuid

from app.db.models import Paper, ParseStatus


def test_create_paper_with_pending_status(db_session):
    paper = Paper(
        id=str(uuid.uuid4()),
        title="Attention Is All You Need",
        oss_pdf_key="papers/test.pdf",
        status=ParseStatus.PENDING,
    )
    db_session.add(paper)
    db_session.commit()
    fetched = db_session.query(Paper).filter_by(title="Attention Is All You Need").one()
    assert fetched.status == ParseStatus.PENDING
