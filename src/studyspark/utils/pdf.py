"""PDF / TXT text extraction.

Primary engine: PyMuPDF (``fitz`` / ``pymupdf``). A pure-Python fallback
(``pypdf``) is used automatically if PyMuPDF is unavailable, blocked, or finds
no text. Imports are lazy so the rest of the app works without PDF libs.
"""

from __future__ import annotations

from typing import BinaryIO

from studyspark.utils.text import clean_text


class PDFExtractionError(Exception):
    """Raised when text cannot be extracted from a document."""


def _as_bytes(data: bytes | bytearray | BinaryIO) -> bytes:
    if hasattr(data, "read"):
        data = data.read()  # type: ignore[assignment]
    if isinstance(data, str):  # pragma: no cover - defensive
        raise PDFExtractionError("PDF data must be bytes, not str.")
    if not isinstance(data, (bytes, bytearray)):
        raise PDFExtractionError("PDF data must be bytes.")
    return bytes(data)


def _extract_pymupdf(raw: bytes, max_pages: int | None) -> str | None:
    """Try PyMuPDF. Return cleaned text, or None if unavailable/no text."""
    try:
        try:
            import pymupdf  # type: ignore
        except Exception:
            import fitz as pymupdf  # type: ignore
    except Exception:
        return None

    try:
        doc = pymupdf.open(stream=raw, filetype="pdf")
    except Exception:
        return None

    try:
        if getattr(doc, "is_encrypted", False) or getattr(doc, "needs_pass", False):
            raise PDFExtractionError("PDF is encrypted/password-protected.")
        page_count = doc.page_count
        limit = page_count if max_pages is None else min(page_count, max_pages)
        chunks: list[str] = []
        for index in range(limit):
            page = doc.load_page(index)
            chunks.append(page.get_text("text") or "")
        text = clean_text("\n\n".join(chunks))
        return text or None
    except PDFExtractionError:
        raise
    except Exception:
        return None
    finally:
        try:
            doc.close()
        except Exception:
            pass


def _extract_pypdf(raw: bytes, max_pages: int | None) -> str | None:
    """Try pure-Python pypdf. Return cleaned text, or None."""
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:
        return None
    try:
        import io

        reader = PdfReader(io.BytesIO(raw))
        if getattr(reader, "is_encrypted", False):
            try:
                if reader.decrypt("") == 0:
                    raise PDFExtractionError("PDF is encrypted/password-protected.")
            except PDFExtractionError:
                raise
            except Exception:
                raise PDFExtractionError("PDF is encrypted/password-protected.") from None
        pages = reader.pages
        limit = len(pages) if max_pages is None else min(len(pages), max_pages)
        chunks = [(pages[i].extract_text() or "") for i in range(limit)]
        text = clean_text("\n\n".join(chunks))
        return text or None
    except PDFExtractionError:
        raise
    except Exception:
        return None


def extract_text_from_pdf(data: bytes | BinaryIO, max_pages: int | None = None) -> str:
    """Extract readable text from PDF bytes or a binary file-like object.

    Tries PyMuPDF first, then pypdf. Raises :class:`PDFExtractionError` for
    empty/corrupt/encrypted input or when no text can be recovered.
    """
    raw = _as_bytes(data)  # type: ignore[arg-type]
    if not raw:
        raise PDFExtractionError("Empty PDF data provided.")

    # 1) PyMuPDF
    text = _extract_pymupdf(raw, max_pages)
    if text:
        return text
    # 2) pypdf fallback
    text = _extract_pypdf(raw, max_pages)
    if text:
        return text

    # Distinguish "couldn't open at all" vs "opened but no text".
    if _looks_like_pdf(raw):
        raise PDFExtractionError(
            "No extractable text found. The PDF may be scanned images; "
            "try a text-based PDF or paste content manually."
        )
    raise PDFExtractionError("Could not open PDF; it may be corrupt or not a PDF.")


def _looks_like_pdf(raw: bytes) -> bool:
    return raw[:5] == b"%PDF-" or b"%PDF" in raw[:1024]


def extract_text_from_txt(data: bytes | str | BinaryIO) -> str:
    """Extract text from TXT bytes/string/file-like, with encoding fallbacks."""
    if hasattr(data, "read"):
        data = data.read()  # type: ignore[assignment]
    if isinstance(data, str):
        return clean_text(data)
    raw = bytes(data or b"")
    if not raw:
        raise PDFExtractionError("Empty text file.")
    for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
        try:
            return clean_text(raw.decode(encoding))
        except UnicodeDecodeError:
            continue
    return clean_text(raw.decode("utf-8", errors="replace"))


def extract_text_from_upload(filename: str, data: bytes) -> str:
    """Dispatch on file extension for uploaded documents."""
    lower = (filename or "").lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(data)
    if lower.endswith(".txt") or lower.endswith(".md"):
        return extract_text_from_txt(data)
    try:
        return extract_text_from_pdf(data)
    except PDFExtractionError:
        return extract_text_from_txt(data)
