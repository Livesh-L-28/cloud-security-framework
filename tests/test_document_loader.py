"""Unit tests for document_loader.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pypdf import PdfWriter

from intelligence.rag.document_loader import (
    DocumentLoadError,
    DocumentNotFoundError,
    EmptyDocumentError,
    UnsupportedFormatError,
    load_document,
)


def test_load_txt_document(tmp_path: Path) -> None:
    """TXT files should load cleanly and preserve filename."""
    file_path = tmp_path / "sample.txt"
    file_path.write_text("S3 Block Public Access prevents public exposure.", encoding="utf-8")

    doc = load_document(file_path)
    assert doc.filename == "sample.txt"
    assert doc.file_format == "txt"
    assert len(doc.sections) == 1
    assert "Block Public Access" in doc.sections[0].text


def test_load_markdown_preserves_headings(tmp_path: Path) -> None:
    """Markdown files should split on headings and preserve section titles."""
    file_path = tmp_path / "iam.md"
    file_path.write_text(
        "# IAM Best Practices\n\nIntro text.\n\n## Least Privilege\n\nGrant minimal permissions.",
        encoding="utf-8",
    )

    doc = load_document(file_path)
    assert doc.file_format == "markdown"
    assert doc.title == "IAM Best Practices"
    assert len(doc.sections) == 2
    assert doc.sections[1].section == "Least Privilege"


def test_load_html_extracts_title_and_headings(tmp_path: Path) -> None:
    """HTML files should extract text, title, and headings while skipping scripts."""
    file_path = tmp_path / "owasp.html"
    file_path.write_text(
        "<html><head><title>OWASP API</title><script>var x=1;</script></head>"
        "<body><h1>BOLA</h1><p>Validate object ownership.</p></body></html>",
        encoding="utf-8",
    )

    doc = load_document(file_path)
    assert doc.file_format == "html"
    assert doc.title == "OWASP API"
    assert any(s.section == "BOLA" and "ownership" in s.text for s in doc.sections)
    assert all("var x=1" not in s.text for s in doc.sections)


def test_load_pdf_preserves_page_numbers(tmp_path: Path) -> None:
    """PDF files should preserve 1-based page numbers."""
    pdf_path = tmp_path / "nist.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    with pdf_path.open("wb") as fh:
        writer.write(fh)

    mock_page = MagicMock()
    mock_page.extract_text.return_value = "NIST CSF 2.0 Govern function."
    mock_reader = MagicMock()
    mock_reader.pages = [mock_page]
    mock_reader.metadata = MagicMock(title="NIST CSF")

    with patch("intelligence.rag.document_loader.PdfReader", return_value=mock_reader):
        doc = load_document(pdf_path)

    assert doc.file_format == "pdf"
    assert doc.title == "NIST CSF"
    assert doc.sections[0].page_number == 1
    assert "Govern" in doc.sections[0].text


def test_load_empty_file_raises(tmp_path: Path) -> None:
    """Empty files should raise EmptyDocumentError."""
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("   \n  ", encoding="utf-8")

    with pytest.raises(EmptyDocumentError):
        load_document(empty_file)


def test_load_missing_file_raises(tmp_path: Path) -> None:
    """Missing files should raise DocumentNotFoundError."""
    with pytest.raises(DocumentNotFoundError):
        load_document(tmp_path / "does_not_exist.txt")


def test_load_unsupported_format_raises(tmp_path: Path) -> None:
    """Unsupported extensions should raise UnsupportedFormatError."""
    bad_file = tmp_path / "data.exe"
    bad_file.write_text("binary", encoding="utf-8")

    with pytest.raises(UnsupportedFormatError):
        load_document(bad_file)


def test_load_corrupt_pdf_raises(tmp_path: Path) -> None:
    """Malformed PDF files should raise DocumentLoadError."""
    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_text("not a pdf", encoding="utf-8")

    with pytest.raises(DocumentLoadError):
        load_document(bad_pdf)


def test_load_document_propagates_source_url(tmp_path: Path) -> None:
    """Source URL should reach LoadedDocument and each DocumentSection."""
    file_path = tmp_path / "guide.txt"
    file_path.write_text("S3 security guidance.", encoding="utf-8")
    url = "https://docs.aws.amazon.com/AmazonS3/latest/userguide/security.html"

    doc = load_document(file_path, source_url=url)
    assert doc.source_url == url
    assert doc.sections[0].source_url == url
