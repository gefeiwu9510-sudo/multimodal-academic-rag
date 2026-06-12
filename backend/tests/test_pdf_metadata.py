from app.services.parsing.pdf_metadata import format_paper_title


def test_format_paper_title_year_authors_title():
    title = format_paper_title(
        year="2024",
        authors="Smith, J.",
        title="Attention Is All You Need",
        fallback="upload.pdf",
    )
    assert title == "2024 - Smith, J. - Attention Is All You Need"


def test_format_paper_title_fallback():
    title = format_paper_title(
        year=None,
        authors=None,
        title=None,
        fallback="my-paper.pdf",
    )
    assert title == "my-paper.pdf"
