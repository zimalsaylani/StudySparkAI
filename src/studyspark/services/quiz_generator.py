"""QuizGenerator — generate quizzes, score answers, persist attempts."""

from __future__ import annotations

import json
from typing import Any

from studyspark.ai import demo, prompts, schemas
from studyspark.ai.gemini_service import AIService, AINotConfiguredError, AIServiceError
from studyspark.constants import (
    DEFAULT_NUM_QUESTIONS,
    DEMO_MODEL_TAG,
    DIFFICULTY_LEVELS,
    MCQ,
    QUESTION_TYPES,
    SHORT_ANSWER,
)
from studyspark.database.db_manager import DatabaseManager
from studyspark.models.quiz import Question, Quiz, QuizAttempt
from studyspark.utils.text import normalize_answer, token_f1, truncate
from studyspark.utils.time import utc_now_iso
from studyspark.utils.validation import clamp_int

# token-F1 threshold for counting a short answer correct (offline grading)
SHORT_ANSWER_F1_THRESHOLD = 0.5


class QuizGenerator:
    """Create quizzes, evaluate answers, and record attempts."""

    def __init__(self, ai: AIService, db: DatabaseManager) -> None:
        self.ai = ai
        self.db = db

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------
    def generate_quiz(
        self,
        text: str,
        num_questions: int = DEFAULT_NUM_QUESTIONS,
        difficulty: str = "Medium",
        question_type: str = MCQ,
        topic: str = "",
        note_id: int | None = None,
        title: str = "",
        persist: bool = False,
    ) -> Quiz:
        """Generate a :class:`Quiz`. Optionally persist it. Falls back to demo."""
        text = (text or "").strip()
        if not text:
            raise ValueError("Cannot generate a quiz from empty text.")
        if difficulty not in DIFFICULTY_LEVELS:
            difficulty = "Medium"
        if question_type not in QUESTION_TYPES:
            question_type = MCQ
        num_questions = clamp_int(num_questions, 1, 30)
        trimmed = truncate(text, 24000)

        questions: list[Question]
        source: str
        if self.ai.available:
            try:
                raw = self.ai.generate_json(
                    prompts.quiz_prompt(trimmed, num_questions, difficulty, question_type, topic),
                    max_output_tokens=4096,
                )
                questions = schemas.validate_quiz_payload(raw, default_difficulty=difficulty)
                source = "gemini"
            except (AINotConfiguredError, AIServiceError, ValueError):
                questions = self._demo_questions(trimmed, num_questions, difficulty, question_type, topic)
                source = "demo-fallback"
        else:
            questions = self._demo_questions(trimmed, num_questions, difficulty, question_type, topic)
            source = "demo"

        # trim to requested count, re-index
        questions = questions[:num_questions]
        for i, q in enumerate(questions):
            q.order_index = i
            if not q.difficulty:
                q.difficulty = difficulty

        quiz = Quiz(
            note_id=note_id,
            title=title or (topic or "Study Quiz").strip() or "Study Quiz",
            topic=topic,
            difficulty=difficulty,
            question_type=question_type,
            num_questions=len(questions),
            source=source,
            questions=questions,
        )
        if persist:
            quiz.id = self.save_quiz(quiz)
        return quiz

    def _demo_questions(
        self, text: str, num_questions: int, difficulty: str, question_type: str, topic: str
    ) -> list[Question]:
        raw = demo.demo_quiz(text, num_questions, difficulty, question_type, topic)
        questions = [schemas.validate_question(r, default_difficulty=difficulty) for r in raw]
        return [q for q in questions if q is not None]

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save_quiz(self, quiz: Quiz) -> int:
        """Persist quiz + questions transactionally. Returns quiz id."""
        with self.db.transaction() as conn:
            cur = conn.execute(
                """INSERT INTO quizzes
                   (note_id, title, topic, difficulty, question_type, num_questions, source, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    quiz.note_id, quiz.title, quiz.topic, quiz.difficulty,
                    quiz.question_type, len(quiz.questions), quiz.source, utc_now_iso(),
                ),
            )
            quiz_id = int(cur.lastrowid or 0)
            for i, q in enumerate(quiz.questions):
                cur = conn.execute(
                    """INSERT INTO questions
                       (quiz_id, type, question, options, correct_answer, explanation, topic, difficulty, order_index)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        quiz_id, q.type, q.question, json.dumps(q.options), q.correct_answer,
                        q.explanation, q.topic, q.difficulty, i,
                    ),
                )
                q.id = int(cur.lastrowid or 0)  # reflect persisted id on the model
                q.quiz_id = quiz_id
                q.order_index = i
            quiz.id = quiz_id
            return quiz_id

    def get_quiz(self, quiz_id: int) -> Quiz | None:
        row = self.db.query_one("SELECT * FROM quizzes WHERE id = ?", (quiz_id,))
        if not row:
            return None
        qrows = self.db.query("SELECT * FROM questions WHERE quiz_id = ? ORDER BY order_index", (quiz_id,))
        questions = [Question.from_row(r) for r in qrows]
        return Quiz.from_row(row, questions)

    def list_quizzes(self, limit: int | None = None) -> list[Quiz]:
        sql = "SELECT * FROM quizzes ORDER BY created_at DESC, id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return [Quiz.from_row(r) for r in self.db.query(sql)]

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------
    def score_answer(self, question: Question, user_answer: str | None) -> bool:
        """Determine correctness for one answer."""
        user_answer = (user_answer or "").strip()
        if not user_answer:
            return False
        if question.type == MCQ:
            return normalize_answer(user_answer) == normalize_answer(question.correct_answer)
        return self._score_short_answer(question, user_answer)

    def _score_short_answer(self, question: Question, user_answer: str) -> bool:
        reference = question.correct_answer
        # exact / substring
        if normalize_answer(user_answer) == normalize_answer(reference):
            return True
        # AI-assisted grading when available
        if self.ai.available:
            try:
                raw = self.ai.generate_json(
                    prompts.short_answer_grading_prompt(question.question, reference, user_answer),
                    max_output_tokens=256,
                )
                if isinstance(raw, dict) and isinstance(raw.get("correct"), bool):
                    return bool(raw["correct"])
            except (AINotConfiguredError, AIServiceError, ValueError):
                pass
        # offline fallback: token F1 + key-term containment
        if token_f1(user_answer, reference) >= SHORT_ANSWER_F1_THRESHOLD:
            return True
        ref_tokens = set(normalize_answer(reference).split())
        key_terms = {t for t in ref_tokens if len(t) > 3}
        if key_terms and key_terms.issubset(set(normalize_answer(user_answer).split())):
            return True
        return False

    def grade(self, quiz: Quiz, answers: dict[int | str, str]) -> dict[str, Any]:
        """Grade a full attempt without persisting. Returns detailed result."""
        per_question: list[dict[str, Any]] = []
        correct_count = 0
        for q in quiz.questions:
            key: int | str = q.id if q.id is not None else q.order_index
            # accept answer keyed by id (int/str), order_index (int/str), or question text
            user_answer = (
                answers.get(key)  # type: ignore[arg-type]
                or answers.get(str(key))  # type: ignore[arg-type]
                or answers.get(q.order_index)  # type: ignore[arg-type]
                or answers.get(str(q.order_index))  # type: ignore[arg-type]
                or answers.get(q.question)  # type: ignore[arg-type]
                or ""
            )
            is_correct = self.score_answer(q, user_answer)
            if is_correct:
                correct_count += 1
            per_question.append({
                "question_id": q.id,
                "order_index": q.order_index,
                "type": q.type,
                "question": q.question,
                "user_answer": user_answer,
                "correct_answer": q.correct_answer,
                "correct": is_correct,
                "explanation": q.explanation,
                "topic": q.topic,
            })
        total = len(quiz.questions)
        percentage = round((correct_count / total) * 100, 1) if total else 0.0
        return {
            "correct_count": correct_count,
            "total": total,
            "score": float(correct_count),
            "percentage": percentage,
            "answers": per_question,
        }

    # ------------------------------------------------------------------
    def record_attempt(
        self,
        quiz_id: int,
        answers: dict[int | str, str],
        duration_seconds: int = 0,
        started_at: str | None = None,
    ) -> QuizAttempt:
        """Grade + persist a quiz attempt."""
        quiz = self.get_quiz(quiz_id)
        if quiz is None:
            raise ValueError(f"Quiz {quiz_id} not found.")
        graded = self.grade(quiz, answers)
        now = utc_now_iso()
        attempt = QuizAttempt(
            quiz_id=quiz_id,
            score=graded["score"],
            total=graded["total"],
            percentage=graded["percentage"],
            correct_count=graded["correct_count"],
            answers=graded["answers"],
            duration_seconds=max(0, int(duration_seconds)),
            started_at=started_at or now,
            completed_at=now,
        )
        new_id = self.db.execute(
            """INSERT INTO quiz_attempts
               (quiz_id, score, total, percentage, correct_count, answers, duration_seconds, started_at, completed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                quiz_id, attempt.score, attempt.total, attempt.percentage, attempt.correct_count,
                json.dumps(attempt.answers), attempt.duration_seconds, attempt.started_at, attempt.completed_at,
            ),
        )
        attempt.id = new_id
        return attempt

    def list_attempts(self, quiz_id: int | None = None, limit: int | None = None) -> list[QuizAttempt]:
        sql = "SELECT * FROM quiz_attempts"
        params: list[Any] = []
        if quiz_id is not None:
            sql += " WHERE quiz_id = ?"
            params.append(quiz_id)
        sql += " ORDER BY completed_at DESC, id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return [QuizAttempt.from_row(r) for r in self.db.query(sql, params)]

    def quiz_history(self, limit: int | None = None) -> list[dict[str, Any]]:
        """Attempts joined with quiz title for display."""
        sql = """
            SELECT a.*, q.title AS quiz_title, q.topic AS topic, q.difficulty AS difficulty
            FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id
            ORDER BY a.completed_at DESC, a.id DESC
        """
        if limit:
            sql += f" LIMIT {int(limit)}"
        return [dict(r) for r in self.db.query(sql)]
