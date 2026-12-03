"""Quiz generation + scoring + persistence tests."""

from __future__ import annotations

import json

import pytest

from studyspark.constants import MCQ, SHORT_ANSWER

SAMPLE_TEXT = (
    "Photosynthesis is the process by which plants convert sunlight into energy. "
    "Chlorophyll is the green pigment that captures light. "
    "The reaction produces glucose and oxygen. "
    "It occurs mainly in the chloroplasts of plant cells. "
    "Sunlight provides the energy for the chemical reaction. "
    "Water and carbon dioxide are the raw materials needed."
)


def test_generate_mcq_quiz_demo(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=3, difficulty="Easy", question_type=MCQ, topic="Biology")
    assert len(q.questions) == 3
    assert q.difficulty == "Easy"
    for question in q.questions:
        assert question.type == MCQ
        assert len(question.options) >= 2
        assert question.correct_answer in question.options
        assert question.question


def test_generate_short_answer(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=2, question_type=SHORT_ANSWER)
    assert all(x.type == SHORT_ANSWER for x in q.questions)


def test_generate_mixed(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=4, question_type="mixed")
    types = {x.type for x in q.questions}
    assert types.issubset({MCQ, SHORT_ANSWER})


def test_invalid_difficulty_normalized(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=1, difficulty="Nonsense")
    assert q.difficulty == "Medium"


def test_num_questions_clamped(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=999, question_type=MCQ)
    assert 1 <= len(q.questions) <= 30


def test_empty_text_raises(quiz):
    with pytest.raises(ValueError):
        quiz.generate_quiz("   ", num_questions=1)


# ---------------- scoring ----------------
def test_mcq_scoring_case_insensitive(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=1, question_type=MCQ)
    question = q.questions[0]
    assert quiz.score_answer(question, question.correct_answer) is True
    assert quiz.score_answer(question, question.correct_answer.upper()) is True
    assert quiz.score_answer(question, "definitely wrong answer") is False
    assert quiz.score_answer(question, "") is False


def test_short_answer_scoring(quiz):
    from studyspark.models.quiz import Question

    q = Question(type=SHORT_ANSWER, question="What pigment captures light?",
                 correct_answer="chlorophyll", options=[])
    assert quiz.score_answer(q, "Chlorophyll") is True
    assert quiz.score_answer(q, "chlorophyll") is True
    assert quiz.score_answer(q, "chlorophyll pigment") is True
    assert quiz.score_answer(q, "mitochondria") is False
    assert quiz.score_answer(q, "") is False


# ---------------- persistence + attempts ----------------
def test_save_and_load_quiz(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=3, question_type=MCQ, persist=True)
    assert q.id is not None
    loaded = quiz.get_quiz(q.id)
    assert loaded is not None
    assert len(loaded.questions) == 3
    assert loaded.questions[0].correct_answer in loaded.questions[0].options


def test_record_attempt_scoring_and_persistence(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=2, question_type=MCQ, persist=True)
    # answer everything correctly
    answers = {str(x.id): x.correct_answer for x in q.questions}
    attempt = quiz.record_attempt(q.id, answers, duration_seconds=30)
    assert attempt.correct_count == 2
    assert attempt.total == 2
    assert attempt.percentage == 100.0
    assert attempt.id is not None

    history = quiz.quiz_history()
    assert len(history) == 1 and history[0]["percentage"] == 100.0

    attempts = quiz.list_attempts(quiz_id=q.id)
    assert len(attempts) == 1
    assert attempts[0].answers[0]["correct"] is True


def test_record_attempt_partial_credit(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=2, question_type=MCQ, persist=True)
    answers = {str(q.questions[0].id): q.questions[0].correct_answer,
               str(q.questions[1].id): "wrong"}
    attempt = quiz.record_attempt(q.id, answers)
    assert attempt.correct_count == 1
    assert attempt.percentage == 50.0


def test_record_attempt_missing_quiz(quiz):
    with pytest.raises(ValueError):
        quiz.record_attempt(99999, {})


def test_attempt_answers_json_serializable(quiz):
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=1, persist=True)
    a = quiz.record_attempt(q.id, {str(q.questions[0].id): "x"})
    json.dumps(a.to_dict())  # should not raise


# ---------------- AI path (mocked Gemini) ----------------
def test_generate_quiz_uses_ai_when_available(quiz, monkeypatch):
    payload = {"questions": [{
        "type": "mcq", "question": "AI question?", "options": ["A", "B", "C", "D"],
        "correct_answer": "A", "explanation": "e", "topic": "t", "difficulty": "Easy",
    }]}
    monkeypatch.setattr(quiz.ai, "api_key" if hasattr(quiz.ai, "api_key") else "_api_key", "fake")
    monkeypatch.setattr(type(quiz.ai), "available", property(lambda self: True))
    monkeypatch.setattr(quiz.ai, "generate_json", lambda *a, **k: payload)
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=1, question_type=MCQ)
    assert q.questions[0].question == "AI question?"
    assert q.source == "gemini"


def test_ai_failure_falls_back_to_demo(quiz, monkeypatch):
    monkeypatch.setattr(type(quiz.ai), "available", property(lambda self: True))

    def boom(*a, **k):
        from studyspark.ai.gemini_service import AIServiceError
        raise AIServiceError("api down")

    monkeypatch.setattr(quiz.ai, "generate_json", boom)
    q = quiz.generate_quiz(SAMPLE_TEXT, num_questions=2, question_type=MCQ)
    assert len(q.questions) >= 1
    assert q.source == "demo-fallback"
