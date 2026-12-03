"""Import checks + required structure + app construction."""

from __future__ import annotations

import importlib
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED_MODULES = [
    "studyspark",
    "studyspark.app",
    "studyspark.config",
    "studyspark.constants",
    "studyspark.database",
    "studyspark.database.db_manager",
    "studyspark.ai",
    "studyspark.ai.gemini_service",
    "studyspark.ai.prompts",
    "studyspark.ai.schemas",
    "studyspark.ai.demo",
    "studyspark.models",
    "studyspark.services",
    "studyspark.services.note_manager",
    "studyspark.services.summarizer",
    "studyspark.services.quiz_generator",
    "studyspark.services.flashcard_manager",
    "studyspark.services.study_session_manager",
    "studyspark.services.progress_tracker",
    "studyspark.ui",
    "studyspark.ui.theme",
    "studyspark.ui.components",
    "studyspark.ui.sidebar",
    "studyspark.pages",
    "studyspark.pages.overview",
    "studyspark.pages.notes",
    "studyspark.pages.summarizer",
    "studyspark.pages.quiz",
    "studyspark.pages.flashcards",
    "studyspark.pages.chat",
    "studyspark.pages.progress",
    "studyspark.pages.settings",
    "studyspark.utils",
    "studyspark.utils.text",
    "studyspark.utils.pdf",
    "studyspark.utils.time",
    "studyspark.utils.validation",
]

REQUIRED_CLASSES = {
    "studyspark.database.db_manager": ["DatabaseManager"],
    "studyspark.services.note_manager": ["NoteManager"],
    "studyspark.ai.gemini_service": ["AIService"],
    "studyspark.services.summarizer": ["Summarizer"],
    "studyspark.services.quiz_generator": ["QuizGenerator"],
    "studyspark.services.flashcard_manager": ["FlashcardManager"],
    "studyspark.services.study_session_manager": ["StudySessionManager"],
    "studyspark.services.progress_tracker": ["ProgressTracker"],
    "studyspark.app": ["StudySparkApp"],
}

REQUIRED_PATHS = [
    "app.py", "pyproject.toml", "requirements.txt", "README.md",
    ".env.example", ".gitignore",
    "src/studyspark/app.py", "src/studyspark/__init__.py",
    "src/studyspark/ai", "src/studyspark/database", "src/studyspark/models",
    "src/studyspark/pages", "src/studyspark/services", "src/studyspark/ui", "src/studyspark/utils",
    "assets", "tests", ".streamlit", ".streamlit/config.toml",
]


@pytest.mark.parametrize("module", REQUIRED_MODULES)
def test_module_imports(module):
    assert importlib.import_module(module) is not None


def test_required_classes_exist():
    for module_name, class_names in REQUIRED_CLASSES.items():
        module = importlib.import_module(module_name)
        for cls in class_names:
            assert hasattr(module, cls), f"{module_name}.{cls} missing"
            assert isinstance(getattr(module, cls), type)


@pytest.mark.parametrize("rel", REQUIRED_PATHS)
def test_required_paths_exist(rel):
    assert os.path.exists(os.path.join(ROOT, rel)), f"missing {rel}"


def test_all_pages_registered():
    from studyspark.pages import PAGES
    from studyspark.constants import NAVIGATION

    for name, _ in NAVIGATION:
        assert name in PAGES, f"page {name} not registered"
    assert len(PAGES) == 8


def test_app_constructs(tmp_path, monkeypatch):
    monkeypatch.setenv("STUDYSPARK_DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    sys.path.insert(0, os.path.join(ROOT, "src"))
    from studyspark.app import StudySparkApp
    from studyspark.config import Settings

    app = StudySparkApp(Settings.from_env())
    assert app.db.foreign_keys_enabled()
    # required OOP composition
    assert app.notes.__class__.__name__ == "NoteManager"
    assert app.summarizer.__class__.__name__ == "Summarizer"
    assert app.quiz.__class__.__name__ == "QuizGenerator"
    assert app.flashcards.__class__.__name__ == "FlashcardManager"
    assert app.sessions.__class__.__name__ == "StudySessionManager"
    assert app.progress.__class__.__name__ == "ProgressTracker"
    assert app.ai.__class__.__name__ == "AIService"
    assert app.db.__class__.__name__ == "DatabaseManager"
    assert app.ai.available is False  # no key -> demo
    app.db.close()


def test_root_app_module_exists():
    # root launcher imports cleanly
    sys.path.insert(0, ROOT)
    sys.path.insert(0, os.path.join(ROOT, "src"))
    import app  # noqa

    assert hasattr(app, "main")
