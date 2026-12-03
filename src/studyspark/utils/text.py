"""Text processing helpers."""

from __future__ import annotations

import re
from collections import Counter

_WORD_RE = re.compile(r"[A-Za-z0-9']+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])")

# Lightweight stopword set for keyword extraction (offline demo mode).
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "when",
    "at", "by", "for", "with", "about", "against", "between", "into",
    "through", "during", "before", "after", "above", "below", "to", "from",
    "up", "down", "in", "out", "on", "off", "over", "under", "again",
    "further", "is", "are", "was", "were", "be", "been", "being", "have",
    "has", "had", "having", "do", "does", "did", "doing", "will", "would",
    "shall", "should", "can", "could", "may", "might", "must", "of", "as",
    "it", "its", "this", "that", "these", "those", "i", "you", "he", "she",
    "we", "they", "them", "their", "there", "here", "which", "who", "whom",
    "what", "where", "why", "how", "not", "no", "nor", "so", "than", "too",
    "very", "s", "t", "just", "don", "now", "also", "such", "any", "each",
    "few", "more", "most", "other", "some", "only", "own", "same",
}


def clean_text(text: str | None) -> str:
    """Normalize whitespace, strip nulls and control chars."""
    if not text:
        return ""
    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    lines = [ln.strip() for ln in text.split("\n")]
    return "\n".join(lines).strip()


def count_words(text: str | None) -> int:
    if not text:
        return 0
    return len(_WORD_RE.findall(text))


def split_sentences(text: str | None) -> list[str]:
    """Split text into sentences (best-effort, dependency-free)."""
    text = clean_text(text)
    if not text:
        return []
    # Protect common abbreviations minimally.
    parts = _SENTENCE_SPLIT_RE.split(text)
    sentences: list[str] = []
    for p in parts:
        p = p.strip()
        if p:
            sentences.append(p)
    if not sentences and text:
        return [text]
    return sentences


def truncate(text: str | None, max_chars: int = 500, suffix: str = "…") -> str:
    if not text:
        return ""
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - len(suffix)].rstrip() + suffix


def tokenize(text: str | None) -> list[str]:
    return [w.lower() for w in _WORD_RE.findall(text or "")]


def extract_keywords(text: str | None, top_n: int = 10, min_len: int = 3) -> list[str]:
    """Frequency-based keyword extraction (offline)."""
    tokens = [
        t for t in tokenize(text)
        if len(t) >= min_len and t not in STOPWORDS and not t.isdigit()
    ]
    counts = Counter(tokens)
    return [word for word, _ in counts.most_common(top_n)]


def normalize_answer(answer: str | None) -> str:
    """Normalize a free-text answer for comparison."""
    if not answer:
        return ""
    a = answer.strip().lower()
    a = re.sub(r"[^\w\s]", "", a)
    a = re.sub(r"\s+", " ", a).strip()
    return a


def token_f1(prediction: str, reference: str) -> float:
    """Token-level F1 between two strings in [0, 1]."""
    pred = normalize_answer(prediction).split()
    ref = normalize_answer(reference).split()
    if not pred and not ref:
        return 1.0
    if not pred or not ref:
        return 0.0
    pred_set = Counter(pred)
    ref_set = Counter(ref)
    overlap = sum((pred_set & ref_set).values())
    if overlap == 0:
        return 0.0
    precision = overlap / len(pred)
    recall = overlap / len(ref)
    return 2 * precision * recall / (precision + recall)


def split_into_chunks(text: str, max_chars: int = 2000) -> list[str]:
    """Split text into chunks no larger than ``max_chars`` on paragraph bounds."""
    text = clean_text(text)
    if len(text) <= max_chars:
        return [text] if text else []
    paragraphs = re.split(r"\n\s*\n", text)
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= max_chars:
            current = f"{current}\n\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            if len(para) > max_chars:
                for i in range(0, len(para), max_chars):
                    chunks.append(para[i : i + max_chars])
                current = ""
            else:
                current = para
    if current:
        chunks.append(current)
    return chunks
