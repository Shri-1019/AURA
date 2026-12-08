
from io import BytesIO

import pytest
from docx import Document

from services.rag.document_loader import (
    DocumentLoader,
    DocumentLoadError,
)


@pytest.fixture
def loader():
    return DocumentLoader()


def create_text_pdf():
    """Create a small PDF containing extractable text."""

    content = b"BT /F1 12 Tf 72 720 Td (AURA PDF extraction works.) Tj ET"

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R "
            b"/MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> "
            b"/Contents 5 0 R >>"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        (
            b"<< /Length "
            + str(len(content)).encode()
            + b" >>\nstream\n"
            + content
            + b"\nendstream"
        ),
    ]

    pdf = b"%PDF-1.4\n"
    offsets = [0]

    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += (
            f"{index} 0 obj\n".encode()
            + obj
            + b"\nendobj\n"
        )

    xref_offset = len(pdf)

    pdf += b"xref\n0 6\n"
    pdf += b"0000000000 65535 f \n"

    for offset in offsets[1:]:
        pdf += f"{offset:010d} 00000 n \n".encode()

    pdf += (
        b"trailer\n<< /Size 6 /Root 1 0 R >>\n"
        + f"startxref\n{xref_offset}\n".encode()
        + b"%%EOF"
    )

    return pdf


def test_load_txt_document(loader):
    content = b"AURA is an advanced AI platform."

    result = loader.load_document("sample.txt", content)

    assert result["file_name"] == "sample.txt"
    assert result["file_type"] == "txt"
    assert result["text"] == "AURA is an advanced AI platform."
    assert result["character_count"] == len(result["text"])
    assert result["page_count"] is None


def test_load_docx_document(loader):
    document = Document()
    document.add_paragraph("AURA uses multiple AI agents.")

    buffer = BytesIO()
    document.save(buffer)

    result = loader.load_document("sample.docx", buffer.getvalue())

    assert result["file_type"] == "docx"
    assert "AURA uses multiple AI agents." in result["text"]


def test_load_pdf_document(loader):
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)

    buffer = BytesIO()
    writer.write(buffer)

    with pytest.raises(DocumentLoadError, match="No readable text"):
        loader.load_document("sample.pdf", buffer.getvalue())


def test_extract_text_from_pdf(loader):
    content = create_text_pdf()

    result = loader.load_document("sample.pdf", content)

    assert result["file_type"] == "pdf"
    assert "AURA PDF extraction works." in result["text"]
    assert result["page_count"] == 1


def test_reject_unsupported_format(loader):
    with pytest.raises(DocumentLoadError, match="Unsupported file format"):
        loader.load_document("sample.xlsx", b"some content")


def test_reject_empty_file(loader):
    with pytest.raises(DocumentLoadError, match="empty"):
        loader.load_document("empty.txt", b"")


def test_reject_file_over_10mb(loader):
    content = b"a" * (10 * 1024 * 1024 + 1)

    with pytest.raises(DocumentLoadError, match="10 MB"):
        loader.load_document("large.txt", content)


def test_reject_invalid_txt_encoding(loader):
    with pytest.raises(DocumentLoadError, match="UTF-8"):
        loader.load_document("invalid.txt", b"\xff\xfe\xfa")


def test_reject_missing_filename(loader):
    with pytest.raises(DocumentLoadError, match="filename"):
        loader.load_document("", b"some content")
