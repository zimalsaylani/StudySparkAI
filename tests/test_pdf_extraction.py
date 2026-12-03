"""PDF + TXT extraction tests (notes upload & extraction)."""

from __future__ import annotations

import pytest

from studyspark.constants import SOURCE_PDF
from studyspark.utils.pdf import (
    PDFExtractionError,
    extract_text_from_pdf,
    extract_text_from_txt,
    extract_text_from_upload,
)


def _make_pdf_bytes(text: str) -> bytes:
    """Create a tiny in-memory PDF containing `text` (no external PDF lib needed)."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = f"BT /F1 24 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_pos = len(out)
    n = len(objs) + 1
    out += f"xref\n0 {n}\n".encode() + b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {n} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF".encode()
    return bytes(out)


def test_extract_text_from_pdf_bytes():
    pdf = _make_pdf_bytes("StudySpark PDF extraction works. Chapter one begins.")
    text = extract_text_from_pdf(pdf)
    assert "StudySpark PDF extraction works" in text


def test_extract_text_from_pdf_rejects_empty():
    with pytest.raises(PDFExtractionError):
        extract_text_from_pdf(b"")


def test_extract_text_from_pdf_rejects_garbage():
    with pytest.raises(PDFExtractionError):
        extract_text_from_pdf(b"this is definitely not a pdf")


def test_extract_text_from_txt_bytes():
    assert "hello" in extract_text_from_txt(b"hello world").lower()


def test_extract_text_from_txt_encoding():
    assert extract_text_from_txt("café".encode("latin-1")) == "café"


def test_dispatch_upload_pdf():
    pdf = _make_pdf_bytes("Dispatch test content for PDF.")
    out = extract_text_from_upload("doc.pdf", pdf)
    assert "Dispatch test content" in out


def test_dispatch_upload_txt():
    out = extract_text_from_upload("notes.txt", b"plain text body")
    assert out == "plain text body"


def test_note_manager_import_pdf(notes):
    pdf = _make_pdf_bytes("Mitochondria is the powerhouse of the cell.")
    note = notes.import_file("bio.pdf", pdf, subject="Science", topic="Cells")
    assert note.source_type == SOURCE_PDF
    assert "powerhouse" in note.content
    assert note.source_filename == "bio.pdf"
