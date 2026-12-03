"""Utility helpers."""

from __future__ import annotations

from studyspark.utils.text import (
    clean_text,
    count_words,
    split_sentences,
    truncate,
    extract_keywords,
)
from studyspark.utils.time import utc_now_iso, today_iso, days_ago_iso
from studyspark.utils.validation import (
    require_non_empty,
    clamp_int,
    safe_filename,
)
from studyspark.utils.pdf import extract_text_from_pdf, extract_text_from_txt, PDFExtractionError

__all__ = [
    "clean_text",
    "count_words",
    "split_sentences",
    "truncate",
    "extract_keywords",
    "utc_now_iso",
    "today_iso",
    "days_ago_iso",
    "require_non_empty",
    "clamp_int",
    "safe_filename",
    "extract_text_from_pdf",
    "extract_text_from_txt",
    "PDFExtractionError",
]
