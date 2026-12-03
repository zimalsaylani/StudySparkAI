"""Render every page headlessly with Streamlit AppTest; assert no exceptions."""

from __future__ import annotations

import os

import pytest

streamlit_testing = pytest.importorskip("streamlit.testing.v1")
AppTest = streamlit_testing.AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "app.py")

NAV_LABELS = [
    "🏠  Overview", "📝  My Notes", "✨  AI Summarizer", "🧠  Quiz Generator",
    "🎴  Flashcards", "💬  AI Study Chat", "📊  My Progress", "⚙️  Settings",
]


@pytest.fixture(autouse=True)
def _env(tmp_path, monkeypatch):
    monkeypatch.setenv("STUDYSPARK_DB_PATH", str(tmp_path / "render.db"))
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("STUDYSPARK_DEMO_MODE", "true")


def _run(label: str | None = None):
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    if label is not None:
        at.session_state["ss_nav_radio"] = label
        at.run()
    return at


def test_default_page_renders():
    at = _run()
    assert len(at.exception) == 0, _fmt(at)


@pytest.mark.parametrize("label", NAV_LABELS)
def test_every_page_renders(label):
    at = _run(label)
    assert len(at.exception) == 0, _fmt(at)


def _fmt(at):
    return "\n".join(f"{e.value}\n{e.stack_trace}" for e in at.exception)
