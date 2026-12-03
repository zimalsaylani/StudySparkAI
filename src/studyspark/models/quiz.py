"""Quiz, Question and QuizAttempt models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from studyspark.constants import DIFFICULTY_LEVELS, MCQ
from studyspark.utils.time import utc_now_iso


@dataclass
class Question:
    """A single quiz question."""

    id: int | None = None
    quiz_id: int | None = None
    type: str = MCQ
    question: str = ""
    options: list[str] = field(default_factory=list)
    correct_answer: str = ""
    explanation: str = ""
    topic: str = ""
    difficulty: str = "Medium"
    order_index: int = 0

    def __post_init__(self) -> None:
        self.question = (self.question or "").strip()
        self.correct_answer = (self.correct_answer or "").strip()
        if self.difficulty not in DIFFICULTY_LEVELS:
            self.difficulty = "Medium"
        # normalize options to a clean list of strings
        cleaned: list[str] = []
        for opt in self.options or []:
            s = str(opt).strip()
            if s:
                cleaned.append(s)
        self.options = cleaned

    def validate(self) -> None:
        if not self.question:
            raise ValueError("Question text cannot be empty.")
        if not self.correct_answer:
            raise ValueError("Question must have a correct answer.")
        if self.type == MCQ:
            if len(self.options) < 2:
                raise ValueError("MCQ requires at least two options.")
            if self.correct_answer not in self.options:
                raise ValueError("Correct answer must be one of the options.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "quiz_id": self.quiz_id,
            "type": self.type,
            "question": self.question,
            "options": list(self.options),
            "correct_answer": self.correct_answer,
            "explanation": self.explanation,
            "topic": self.topic,
            "difficulty": self.difficulty,
            "order_index": self.order_index,
        }

    @classmethod
    def from_row(cls, row: Any) -> "Question":
        import json

        data = dict(row)
        raw_options = data.get("options", "[]")
        if isinstance(raw_options, str):
            try:
                options = json.loads(raw_options)
            except json.JSONDecodeError:
                options = []
        else:
            options = raw_options or []
        return cls(
            id=data.get("id"),
            quiz_id=data.get("quiz_id"),
            type=data.get("type", MCQ) or MCQ,
            question=data.get("question", ""),
            options=options,
            correct_answer=data.get("correct_answer", ""),
            explanation=data.get("explanation", "") or "",
            topic=data.get("topic", "") or "",
            difficulty=data.get("difficulty", "Medium") or "Medium",
            order_index=data.get("order_index", 0) or 0,
        )


@dataclass
class Quiz:
    """A generated quiz with its questions."""

    id: int | None = None
    note_id: int | None = None
    title: str = "Quiz"
    topic: str = ""
    difficulty: str = "Medium"
    question_type: str = MCQ
    num_questions: int = 0
    source: str = ""
    questions: list[Question] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        if self.difficulty not in DIFFICULTY_LEVELS:
            self.difficulty = "Medium"
        if self.num_questions <= 0:
            self.num_questions = len(self.questions)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "note_id": self.note_id,
            "title": self.title,
            "topic": self.topic,
            "difficulty": self.difficulty,
            "question_type": self.question_type,
            "num_questions": self.num_questions,
            "source": self.source,
            "questions": [q.to_dict() for q in self.questions],
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row: Any, questions: list[Question] | None = None) -> "Quiz":
        data = dict(row)
        return cls(
            id=data.get("id"),
            note_id=data.get("note_id"),
            title=data.get("title", "Quiz"),
            topic=data.get("topic", "") or "",
            difficulty=data.get("difficulty", "Medium") or "Medium",
            question_type=data.get("question_type", MCQ) or MCQ,
            num_questions=data.get("num_questions", 0) or 0,
            source=data.get("source", "") or "",
            questions=questions or [],
            created_at=data.get("created_at", utc_now_iso()),
        )


@dataclass
class QuizAttempt:
    """A completed attempt at a quiz."""

    id: int | None = None
    quiz_id: int | None = None
    score: float = 0.0
    total: int = 0
    percentage: float = 0.0
    correct_count: int = 0
    answers: list[dict[str, Any]] = field(default_factory=list)
    duration_seconds: int = 0
    started_at: str = field(default_factory=utc_now_iso)
    completed_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "quiz_id": self.quiz_id,
            "score": self.score,
            "total": self.total,
            "percentage": self.percentage,
            "correct_count": self.correct_count,
            "answers": self.answers,
            "duration_seconds": self.duration_seconds,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_row(cls, row: Any) -> "QuizAttempt":
        import json

        data = dict(row)
        raw_answers = data.get("answers", "[]")
        if isinstance(raw_answers, str):
            try:
                answers = json.loads(raw_answers)
            except json.JSONDecodeError:
                answers = []
        else:
            answers = raw_answers or []
        return cls(
            id=data.get("id"),
            quiz_id=data.get("quiz_id"),
            score=data.get("score", 0.0) or 0.0,
            total=data.get("total", 0) or 0,
            percentage=data.get("percentage", 0.0) or 0.0,
            correct_count=data.get("correct_count", 0) or 0,
            answers=answers,
            duration_seconds=data.get("duration_seconds", 0) or 0,
            started_at=data.get("started_at", utc_now_iso()),
            completed_at=data.get("completed_at", utc_now_iso()),
        )
