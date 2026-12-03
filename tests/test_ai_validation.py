"""AI service response validation + retry + graceful error tests (mocked Gemini)."""

from __future__ import annotations

import json

import pytest

from studyspark.ai import schemas
from studyspark.ai.gemini_service import (
    AIService,
    AINotConfiguredError,
    AIServiceError,
    RateLimitError,
)
from studyspark.constants import MCQ, SHORT_ANSWER


# ---------------- JSON extraction ----------------
def test_extract_json_plain():
    assert schemas.extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_fenced():
    raw = 'Here you go:\n```json\n{"a": 1, "b": [2,3]}\n```\nThanks!'
    assert schemas.extract_json(raw) == {"a": 1, "b": [2, 3]}


def test_extract_json_array():
    assert schemas.extract_json("noise [1, 2, 3] tail") == [1, 2, 3]


def test_extract_json_invalid_raises():
    with pytest.raises(ValueError):
        schemas.extract_json("no json here at all")


def test_extract_json_empty_raises():
    with pytest.raises(ValueError):
        schemas.extract_json("   ")


# ---------------- summary validation ----------------
def test_validate_summary_payload():
    obj = {
        "summary": "  A clear summary.  ",
        "key_points": ["one", "two", "", None],
        "definitions": [{"term": "T", "definition": "D"}, {"bad": 1}, "X: Y"],
        "chapters": [{"title": "C1", "summary": "s"}, {"title": "C2"}],
    }
    out = schemas.validate_summary_payload(obj)
    assert out["summary"] == "A clear summary."
    assert out["key_points"] == ["one", "two"]
    assert {"term": "T", "definition": "D"} in out["definitions"]
    assert {"term": "X", "definition": "Y"} in out["definitions"]
    assert out["chapters"] == [{"title": "C1", "summary": "s"}]


def test_validate_summary_missing_summary_raises():
    with pytest.raises(ValueError):
        schemas.validate_summary_payload({"key_points": []})


# ---------------- quiz validation ----------------
def _mcq(correct="B", options=None):
    return {
        "type": "mcq", "question": "Q?", "options": options or ["A", "B", "C", "D"],
        "correct_answer": correct, "explanation": "because", "topic": "t", "difficulty": "Hard",
    }


def test_validate_quiz_payload_mcq():
    obj = {"questions": [_mcq()]}
    qs = schemas.validate_quiz_payload(obj)
    assert len(qs) == 1 and qs[0].type == MCQ and qs[0].correct_answer == "B"


def test_mcq_correct_snapped_to_option_case_insensitive():
    q = _mcq(correct="b")
    qs = schemas.validate_quiz_payload({"questions": [q]})
    assert qs[0].correct_answer == "B"


def test_mcq_dropped_when_correct_not_in_options():
    bad = _mcq(correct="Z", options=["A", "B", "C", "D"])
    with pytest.raises(ValueError):
        schemas.validate_quiz_payload({"questions": [bad]})


def test_mcq_dropped_when_too_few_options():
    bad = {"type": "mcq", "question": "Q", "options": ["A"], "correct_answer": "A"}
    with pytest.raises(ValueError):
        schemas.validate_quiz_payload({"questions": [bad]})


def test_short_answer_validation():
    raw = {"type": "short_answer", "question": "Define X", "options": [], "correct_answer": "answer", "explanation": "e"}
    qs = schemas.validate_quiz_payload({"questions": [raw]})
    assert qs[0].type == SHORT_ANSWER and qs[0].options == []


def test_invalid_questions_skipped_not_crash():
    obj = {"questions": [_mcq(), {"type": "mcq", "question": "", "options": [], "correct_answer": ""}, "garbage", 42]}
    qs = schemas.validate_quiz_payload(obj)
    assert len(qs) == 1


def test_unknown_type_defaults_mcq():
    raw = {"type": "weird", "question": "Q", "options": ["A", "B"], "correct_answer": "A"}
    qs = schemas.validate_quiz_payload({"questions": [raw]})
    assert qs[0].type == MCQ


# ---------------- flashcard validation ----------------
def test_validate_flashcards_payload():
    obj = {"flashcards": [{"front": "f", "back": "b", "topic": "t"}, {"front": "", "back": "x"}, {"front": "y"}]}
    cards = schemas.validate_flashcards_payload(obj)
    assert cards == [{"front": "f", "back": "b", "topic": "t"}]


def test_flashcards_empty_raises():
    with pytest.raises(ValueError):
        schemas.validate_flashcards_payload({"flashcards": []})


# ---------------- AIService behavior (mocked network) ----------------
def test_ai_not_configured_raises():
    svc = AIService(api_key=None)
    assert svc.available is False
    with pytest.raises(AINotConfiguredError):
        svc.generate_text("hi")
    with pytest.raises(AINotConfiguredError):
        svc.generate_json("hi")


def test_generate_text_with_mocked_model(monkeypatch):
    svc = AIService(api_key="fake-key-not-real", model="gemini-1.5-flash")
    monkeypatch.setattr(svc, "_call_model", lambda *a, **k: "hello world")
    assert svc.generate_text("say hi") == "hello world"
    assert svc.available is True


def test_generate_json_with_mocked_model(monkeypatch):
    svc = AIService(api_key="fake")
    monkeypatch.setattr(svc, "_call_model", lambda *a, **k: '```json\n{"ok": true}\n```')
    assert svc.generate_json("give json") == {"ok": True}


def test_retry_on_transient_then_success(monkeypatch):
    svc = AIService(api_key="fake", max_retries=3)
    calls = {"n": 0}

    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] < 3:
            raise TimeoutError("timed out")
        return "recovered"

    monkeypatch.setattr(svc, "_call_model", flaky)
    monkeypatch.setattr("time.sleep", lambda *_a, **_k: None)
    assert svc.generate_text("x") == "recovered"
    assert calls["n"] == 3


def test_rate_limit_raises_typed(monkeypatch):
    svc = AIService(api_key="fake", max_retries=1)

    def boom(*a, **k):
        raise RuntimeError("429 ResourceExhausted: quota exceeded")

    monkeypatch.setattr(svc, "_call_model", boom)
    monkeypatch.setattr("time.sleep", lambda *_a, **_k: None)
    with pytest.raises(RateLimitError):
        svc.generate_text("x")


def test_fatal_error_raises_service_error(monkeypatch):
    svc = AIService(api_key="fake", max_retries=1)
    monkeypatch.setattr(svc, "_call_model", lambda *a, **k: (_ for _ in ()).throw(ValueError("bad request")))
    monkeypatch.setattr("time.sleep", lambda *_a, **_k: None)
    with pytest.raises(AIServiceError):
        svc.generate_text("x")


def test_api_key_never_in_status():
    svc = AIService(api_key="SUPER_SECRET_KEY_12345")
    assert svc.masked_status() == "Configured"
    assert "SUPER_SECRET" not in json.dumps(svc.masked_status())
