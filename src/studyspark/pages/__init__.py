"""Streamlit pages."""

from __future__ import annotations

from studyspark.pages import (
    overview,
    notes,
    summarizer,
    quiz,
    flashcards,
    chat,
    progress,
    settings,
)

PAGES = {
    "Overview": overview.render,
    "My Notes": notes.render,
    "AI Summarizer": summarizer.render,
    "Quiz Generator": quiz.render,
    "Flashcards": flashcards.render,
    "AI Study Chat": chat.render,
    "My Progress": progress.render,
    "Settings": settings.render,
}

__all__ = ["PAGES", "overview", "notes", "summarizer", "quiz", "flashcards", "chat", "progress", "settings"]
