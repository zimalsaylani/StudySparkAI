"""Offline demo-mode content generation.

When no Gemini API key is configured (and demo mode is on), StudySpark still
needs to be demonstrable end-to-end. These *deterministic, local* heuristics
produce clearly-labelled "offline demo" content. They are NOT AI output and
are never represented as Gemini-generated; results are tagged with
``model = DEMO_MODEL_TAG``.
"""

from __future__ import annotations

import re

from studyspark.constants import DEMO_MODEL_TAG, MCQ, SHORT_ANSWER
from studyspark.utils.text import (
    extract_keywords,
    split_sentences,
    truncate,
    clean_text,
)

# Definition-like patterns: "Term is ...", "Term: ...", "Term — ..."
_DEF_PATTERNS = [
    re.compile(r"^([A-Z][\w\s\-]{1,60}?)\s+is\s+(.+)$"),
    re.compile(r"^([A-Z][\w\s\-]{1,60}?)\s*[:\-—]\s+(.+)$"),
    re.compile(r"^([A-Z][\w\s\-]{1,60}?)\s+refers to\s+(.+)$", re.IGNORECASE),
    re.compile(r"^([A-Z][\w\s\-]{1,60}?)\s+means\s+(.+)$", re.IGNORECASE),
]

_HEADING_RE = re.compile(r"^\s{0,3}(?:#{1,6}\s+|[A-Z][A-Z0-9 \-]{3,60}|(?:Chapter|Section|Unit|Part)\s+\d+.*)\s*$", re.MULTILINE)


def _sentences(text: str) -> list[str]:
    return [s for s in split_sentences(text) if len(s.split()) >= 3]


def demo_summary(text: str, style: str = "medium") -> dict:
    """Heuristic summary + key points + definitions + chapters."""
    text = clean_text(text)
    sentences = _sentences(text)
    keywords = extract_keywords(text, top_n=8)

    # Rank sentences by keyword coverage for extractive summary.
    def score(s: str) -> float:
        low = s.lower()
        return sum(1 for k in keywords if k in low) + (0.1 if len(s.split()) > 8 else 0)

    ranked = sorted(sentences, key=score, reverse=True)
    n = {"short": 2, "medium": 5, "detailed": 9}.get(style, 5)
    top = sorted(ranked[:n], key=lambda s: sentences.index(s))  # restore order
    summary = " ".join(top) if top else truncate(text, 600)
    if style == "detailed" and keywords:
        summary += "\n\nKey terms: " + ", ".join(keywords)

    key_points = [truncate(s, 160) for s in ranked[: min(6, len(ranked))]]

    definitions: list[dict[str, str]] = []
    for s in sentences:
        for pat in _DEF_PATTERNS:
            m = pat.match(s.strip())
            if m:
                term = m.group(1).strip()
                definition = m.group(2).strip().rstrip(".")
                if 1 <= len(term.split()) <= 6 and len(definition) > 3:
                    definitions.append({"term": term, "definition": definition + "."})
                break
        if len(definitions) >= 6:
            break

    chapters = _demo_chapters(text)

    return {
        "summary": summary,
        "key_points": key_points,
        "definitions": definitions,
        "chapters": chapters,
        "model": DEMO_MODEL_TAG,
    }


def _demo_chapters(text: str) -> list[dict[str, str]]:
    """Split into chapter-like sections by headings or paragraph blocks."""
    text = clean_text(text)
    # Try heading-based split.
    matches = list(_HEADING_RE.finditer(text))
    if len(matches) >= 2:
        chapters: list[dict[str, str]] = []
        for i, m in enumerate(matches):
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            body = text[start:end].strip()
            title = m.group(0).lstrip("#").strip() or f"Section {i + 1}"
            sents = _sentences(body)
            summary = " ".join(sents[:2]) if sents else truncate(body, 160)
            if summary:
                chapters.append({"title": title, "summary": truncate(summary, 240)})
        if chapters:
            return chapters[:12]

    # Fallback: split into ~3 equal paragraph groups.
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(paras) >= 3:
        group = max(1, len(paras) // 3)
        chapters = []
        for i in range(0, len(paras), group):
            chunk = " ".join(paras[i : i + group])
            sents = _sentences(chunk)
            summary = " ".join(sents[:2]) if sents else truncate(chunk, 160)
            chapters.append({"title": f"Part {i // group + 1}", "summary": truncate(summary, 240)})
        return chapters[:12]
    return []


def demo_quiz(
    text: str,
    num_questions: int = 5,
    difficulty: str = "Medium",
    question_type: str = MCQ,
    topic: str = "",
) -> list[dict]:
    """Generate simple offline questions from sentences/keywords.

    Honest limitation: these are heuristic, not as strong as Gemini. Clearly
    labelled as demo output by the caller.
    """
    text = clean_text(text)
    sentences = _sentences(text)
    keywords = extract_keywords(text, top_n=max(num_questions * 2, 12))
    if not sentences:
        sentences = [text or "the topic"]

    questions: list[dict] = []
    keyword_pool = keywords or ["concept", "topic", "definition", "example"]
    difficulty = difficulty.title()

    i = 0
    while len(questions) < num_questions:
        sent = sentences[i % len(sentences)]
        # choose a keyword present in this sentence as the answer target
        present = [k for k in keyword_pool if k.lower() in sent.lower()]
        answer_word = present[0] if present else keyword_pool[i % len(keyword_pool)]

        want_mcq = question_type == MCQ or (question_type == "mixed" and i % 2 == 0)
        if want_mcq:
            # Build a cloze-style MCQ: blank out the answer word.
            blanked = re.sub(re.escape(answer_word), "_____", sent, count=1, flags=re.IGNORECASE)
            if blanked == sent:  # answer word not literally present
                q_text = f"Which term best completes this statement? “{truncate(sent, 120)}”"
            else:
                q_text = f"Fill in the blank: {truncate(blanked, 140)}"
            # distractors from other keywords
            distractors = [k for k in keyword_pool if k.lower() != answer_word.lower()][:3]
            while len(distractors) < 3:
                distractors.append(f"Not {answer_word}")
            options = [answer_word] + distractors[:3]
            # rotate correct answer position deterministically
            shift = i % len(options)
            options = options[shift:] + options[:shift]
            questions.append({
                "type": MCQ,
                "question": q_text,
                "options": options,
                "correct_answer": answer_word,
                "explanation": f"Based on the note: “{truncate(sent, 160)}”",
                "topic": topic or answer_word.title(),
                "difficulty": difficulty,
            })
        else:
            questions.append({
                "type": SHORT_ANSWER,
                "question": f"In your own words, what does “{answer_word}” mean in this context?\n“{truncate(sent, 140)}”",
                "options": [],
                "correct_answer": answer_word,
                "explanation": f"The note states: “{truncate(sent, 160)}”",
                "topic": topic or answer_word.title(),
                "difficulty": difficulty,
            })
        i += 1

    return questions[:num_questions]


def demo_flashcards(text: str, num_cards: int = 8, topic: str = "", subject: str = "") -> list[dict]:
    """Generate simple offline flashcards."""
    text = clean_text(text)
    sentences = _sentences(text)
    keywords = extract_keywords(text, top_n=max(num_cards * 2, 12))
    cards: list[dict] = []

    # Definition-style cards first.
    for s in sentences:
        for pat in _DEF_PATTERNS:
            m = pat.match(s.strip())
            if m:
                term, definition = m.group(1).strip(), m.group(2).strip().rstrip(".")
                if 1 <= len(term.split()) <= 6:
                    cards.append({
                        "front": f"What is {term}?",
                        "back": definition + ".",
                        "topic": topic or term.title(),
                    })
                break
        if len(cards) >= num_cards:
            break

    # Fill remaining with keyword cards.
    i = 0
    while len(cards) < num_cards:
        if not sentences:
            break
        sent = sentences[i % len(sentences)]
        words = [w for w in re.findall(r"[A-Za-z][\w\-]+", sent) if len(w) > 3]
        key = keywords[i % len(keywords)] if keywords else (words[0] if words else "concept")
        cards.append({
            "front": f"Recall: what relates to “{key}”?",
            "back": truncate(sent, 180),
            "topic": topic or key.title(),
        })
        i += 1
        if i > len(sentences) * 4 + num_cards:
            break

    # de-duplicate
    seen = set()
    unique: list[dict] = []
    for c in cards:
        k = c["front"].lower()
        if k not in seen:
            seen.add(k)
            unique.append(c)
    return unique[:num_cards]


def demo_recommendations(weak_topics: list[str]) -> list[str]:
    """Simple offline practice recommendations."""
    recs: list[str] = []
    for t in weak_topics[:4]:
        recs.append(f"Review “{t}” in your notes, then retake a quiz on it.")
    recs.append("Create flashcards for any concepts you got wrong and mark them 'Need Practice'.")
    recs.append("Use AI Study Chat to ask for a simple explanation of your weakest topic.")
    if not weak_topics:
        recs.insert(0, "Great work! Keep a steady daily study habit and quiz yourself regularly.")
    return recs
