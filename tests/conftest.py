"""Pytest fixtures. Ensures `src` is importable; provides temp DB + fake AI."""

from __future__ import annotations

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from studyspark.ai.gemini_service import AIService  # noqa: E402
from studyspark.database.db_manager import DatabaseManager  # noqa: E402
from studyspark.services.flashcard_manager import FlashcardManager  # noqa: E402
from studyspark.services.note_manager import NoteManager  # noqa: E402
from studyspark.services.progress_tracker import ProgressTracker  # noqa: E402
from studyspark.services.quiz_generator import QuizGenerator  # noqa: E402
from studyspark.services.study_session_manager import StudySessionManager  # noqa: E402
from studyspark.services.summarizer import Summarizer  # noqa: E402


@pytest.fixture
def db(tmp_path):
    manager = DatabaseManager(tmp_path / "test_studyspark.db")
    yield manager
    manager.close()


@pytest.fixture
def ai():
    # no key -> demo mode; never performs network calls in tests
    return AIService(api_key=None, model="gemini-1.5-flash", demo_mode=True)


@pytest.fixture
def notes(db):
    return NoteManager(db)


@pytest.fixture
def summarizer(ai, notes):
    return Summarizer(ai, notes)


@pytest.fixture
def quiz(db, ai):
    return QuizGenerator(ai, db)


@pytest.fixture
def flashcards(db, ai):
    return FlashcardManager(ai, db)


@pytest.fixture
def sessions(db):
    return StudySessionManager(db)


@pytest.fixture
def progress(db, ai):
    return ProgressTracker(db, ai)
