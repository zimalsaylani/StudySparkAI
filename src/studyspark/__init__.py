"""StudySpark AI — a premium AI-powered EdTech study companion.

Public surface
--------------
``StudySparkApp`` is the top-level orchestrator. The supporting OOP building
blocks live in sub-packages:

* :mod:`studyspark.database` — persistence (``DatabaseManager``)
* :mod:`studyspark.services` — domain logic (``NoteManager``, ``Summarizer``,
  ``QuizGenerator``, ``FlashcardManager``, ``StudySessionManager``,
  ``ProgressTracker``)
* :mod:`studyspark.ai` — Gemini integration (``AIService``)
* :mod:`studyspark.models` — dataclasses
* :mod:`studyspark.ui` — Streamlit design system
* :mod:`studyspark.utils` — helpers (PDF, text, validation, time)
"""

from __future__ import annotations

__version__ = "1.0.0"
__app_name__ = "StudySpark AI"

__all__ = ["__version__", "__app_name__", "StudySparkApp"]


def __getattr__(name: str):  # lazy re-export to avoid import cycles
    if name == "StudySparkApp":
        from studyspark.app import StudySparkApp

        return StudySparkApp
    raise AttributeError(name)
