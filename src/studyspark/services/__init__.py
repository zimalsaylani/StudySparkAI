"""Domain services."""

from __future__ import annotations

from studyspark.services.note_manager import NoteManager
from studyspark.services.summarizer import Summarizer
from studyspark.services.quiz_generator import QuizGenerator
from studyspark.services.flashcard_manager import FlashcardManager
from studyspark.services.study_session_manager import StudySessionManager
from studyspark.services.progress_tracker import ProgressTracker

__all__ = [
    "NoteManager",
    "Summarizer",
    "QuizGenerator",
    "FlashcardManager",
    "StudySessionManager",
    "ProgressTracker",
]
