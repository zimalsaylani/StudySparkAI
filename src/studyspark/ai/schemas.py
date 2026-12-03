"""Validation of AI-generated structured output.

Gemini is asked for JSON, but we never trust it blindly. These functions
extract JSON from noisy model output and validate/coerce it into our domain
shapes, dropping malformed entries.
"""

from __future__ import annotations

import json
from typing import Any

from studyspark.constants import MCQ, SHORT_ANSWER
from studyspark.models.quiz import Question
from studyspark.utils.text import clean_text


def extract_json(raw: str) -> Any:
    """Best-effort JSON extraction from model output.

    Handles ```json fenced``` blocks, leading/trailing prose, and raw JSON.
    Raises ``ValueError`` if no valid JSON can be recovered.
    """
    if raw is None:
        raise ValueError("Empty model output.")
    text = raw.strip()
    if not text:
        raise ValueError("Empty model output.")

    # Strip markdown code fences.
    if text.startswith("```"):
        lines = text.splitlines()
        # drop first fence line and trailing fence
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
        if text.lower().startswith("json"):
            text = text[4:].lstrip()

    # Direct parse.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find first balanced {...} or [...].
    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        end = text.rfind(closer)
        if start != -1 and end != -1 and end > start:
            candidate = text[start : end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue

    raise ValueError(f"Could not extract valid JSON from model output: {raw[:200]!r}")


# ----------------------------------------------------------------------
# Summary
# ----------------------------------------------------------------------
def validate_summary_payload(obj: Any) -> dict[str, Any]:
    """Coerce a summary payload into a clean structure."""
    if not isinstance(obj, dict):
        raise ValueError("Summary payload must be a JSON object.")

    summary = clean_text(str(obj.get("summary", "")).strip())
    if not summary:
        raise ValueError("Summary payload missing 'summary'.")

    key_points: list[str] = []
    for p in obj.get("key_points") or []:
        if p is None:
            continue
        s = clean_text(str(p)).strip()
        if s and s.lower() != "none":
            key_points.append(s)

    definitions: list[dict[str, str]] = []
    for d in obj.get("definitions") or []:
        if isinstance(d, dict):
            term = str(d.get("term", "")).strip()
            definition = str(d.get("definition", "")).strip()
        elif isinstance(d, str) and ":" in d:
            term, _, definition = d.partition(":")
            term, definition = term.strip(), definition.strip()
        else:
            continue
        if term and definition:
            definitions.append({"term": term, "definition": definition})

    chapters: list[dict[str, str]] = []
    for c in obj.get("chapters") or []:
        if isinstance(c, dict):
            title = str(c.get("title", "")).strip() or "Section"
            csum = str(c.get("summary", "")).strip()
            if csum:
                chapters.append({"title": title, "summary": csum})
        elif isinstance(c, str) and c.strip():
            chapters.append({"title": "Section", "summary": c.strip()})

    return {
        "summary": summary,
        "key_points": key_points,
        "definitions": definitions,
        "chapters": chapters,
    }


# ----------------------------------------------------------------------
# Quiz
# ----------------------------------------------------------------------
def _norm(s: str) -> str:
    return " ".join(str(s).split()).strip().lower()


def validate_question(raw: Any, default_difficulty: str = "Medium") -> Question | None:
    """Validate one raw question dict; return a Question or None."""
    if not isinstance(raw, dict):
        return None
    qtype = str(raw.get("type", MCQ)).strip().lower()
    if qtype not in (MCQ, SHORT_ANSWER):
        qtype = MCQ
    question = clean_text(str(raw.get("question", "")).strip())
    correct = str(raw.get("correct_answer", "")).strip()
    explanation = clean_text(str(raw.get("explanation", "")).strip())
    topic = str(raw.get("topic", "")).strip()
    difficulty = str(raw.get("difficulty", default_difficulty)).strip().title()
    if difficulty not in ("Easy", "Medium", "Hard"):
        difficulty = default_difficulty
    if not question or not correct:
        return None

    if qtype == MCQ:
        options = [str(o).strip() for o in (raw.get("options") or []) if str(o).strip()]
        # de-duplicate preserving order
        seen: list[str] = []
        for o in options:
            if _norm(o) not in {_norm(x) for x in seen}:
                seen.append(o)
        options = seen
        if len(options) < 2:
            return None
        # ensure correct answer is exactly one of the options
        if _norm(correct) not in {_norm(o) for o in options}:
            # try to snap correct to a matching option (case/space-insensitive)
            snapped = next((o for o in options if _norm(o) == _norm(correct)), None)
            if snapped is None:
                return None
            correct = snapped
        else:
            correct = next(o for o in options if _norm(o) == _norm(correct))
        return Question(
            type=MCQ,
            question=question,
            options=options,
            correct_answer=correct,
            explanation=explanation,
            topic=topic,
            difficulty=difficulty,
        )

    # short_answer
    return Question(
        type=SHORT_ANSWER,
        question=question,
        options=[],
        correct_answer=correct,
        explanation=explanation,
        topic=topic,
        difficulty=difficulty,
    )


def validate_quiz_payload(obj: Any, default_difficulty: str = "Medium") -> list[Question]:
    """Extract a list of valid Questions from a quiz payload."""
    if isinstance(obj, dict):
        raw_list = obj.get("questions") or obj.get("items") or []
    elif isinstance(obj, list):
        raw_list = obj
    else:
        raise ValueError("Quiz payload must be a JSON object with 'questions'.")
    if not isinstance(raw_list, list):
        raise ValueError("'questions' must be a list.")

    questions: list[Question] = []
    for raw in raw_list:
        q = validate_question(raw, default_difficulty=default_difficulty)
        if q is not None:
            questions.append(q)
    if not questions:
        raise ValueError("No valid questions in AI output.")
    return questions


# ----------------------------------------------------------------------
# Flashcards
# ----------------------------------------------------------------------
def validate_flashcards_payload(obj: Any) -> list[dict[str, str]]:
    """Extract valid {front, back, topic} cards."""
    if isinstance(obj, dict):
        raw_list = obj.get("flashcards") or obj.get("cards") or []
    elif isinstance(obj, list):
        raw_list = obj
    else:
        raise ValueError("Flashcard payload must be a JSON object with 'flashcards'.")
    if not isinstance(raw_list, list):
        raise ValueError("'flashcards' must be a list.")

    cards: list[dict[str, str]] = []
    for raw in raw_list:
        if not isinstance(raw, dict):
            continue
        front = clean_text(str(raw.get("front", "")).strip())
        back = clean_text(str(raw.get("back", "")).strip())
        topic = str(raw.get("topic", "")).strip()
        if front and back:
            cards.append({"front": front, "back": back, "topic": topic})
    if not cards:
        raise ValueError("No valid flashcards in AI output.")
    return cards
