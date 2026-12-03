"""StudySparkApp — top-level orchestrator (composition root).

Wires together the database, services, AI layer, and Streamlit UI. Owns the
navigation state and page dispatch. Uses composition (not inheritance).
"""

from __future__ import annotations

import streamlit as st

from studyspark.ai.gemini_service import AIService
from studyspark.config import Settings, configure_logging
from studyspark.constants import APP_NAME, APP_TAGLINE, APP_VERSION, NAVIGATION
from studyspark.database.db_manager import DatabaseManager
from studyspark.pages import PAGES
from studyspark.services.flashcard_manager import FlashcardManager
from studyspark.services.note_manager import NoteManager
from studyspark.services.progress_tracker import ProgressTracker
from studyspark.services.quiz_generator import QuizGenerator
from studyspark.services.study_session_manager import StudySessionManager
from studyspark.services.summarizer import Summarizer
from studyspark.ui.sidebar import render_sidebar
from studyspark.ui.theme import inject_theme


class StudySparkApp:
    """Application root: builds services and renders the Streamlit UI."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings.from_env()
        configure_logging(self.settings.log_level)

        # --- persistence ---
        self.db = DatabaseManager(self.settings.db_path)

        # --- AI ---
        self.ai = AIService(
            api_key=self.settings.gemini_api_key,
            model=self.settings.gemini_model,
            demo_mode=self.settings.demo_mode,
        )

        # --- services (composition) ---
        self.notes = NoteManager(self.db)
        self.summarizer = Summarizer(self.ai, self.notes)
        self.quiz = QuizGenerator(self.ai, self.db)
        self.flashcards = FlashcardManager(self.ai, self.db)
        self.sessions = StudySessionManager(self.db)
        self.progress = ProgressTracker(self.db, self.ai)

        # convenient aliases matching required class names
        self.note_manager = self.notes
        self.progress_tracker = self.progress
        self.study_session_manager = self.sessions

    # ------------------------------------------------------------------
    @property
    def display_name(self) -> str:
        """Personalized greeting name (from preferences/env), never a secret."""
        row = self.db.query_one("SELECT value FROM app_settings WHERE key = 'user_name'")
        if row and row["value"]:
            return row["value"].strip()
        return (self.settings.user_name or "there").strip() or "there"

    @property
    def ai_available(self) -> bool:
        return self.ai.available

    # ------------------------------------------------------------------
    def run(self) -> None:
        """Configure Streamlit, render sidebar, dispatch to the active page."""
        st.set_page_config(
            page_title=f"{APP_NAME} — {APP_TAGLINE}",
            page_icon="📚",
            layout="wide",
            initial_sidebar_state="expanded",
            menu_items={
                "Get Help": "https://aistudio.google.com/app/apikey",
                "Report a bug": None,
                "About": f"# {APP_NAME}\n{APP_TAGLINE}\n\nv{APP_VERSION}",
            },
        )
        inject_theme()

        names = [n for n, _ in NAVIGATION]
        icons = {n: i for n, i in NAVIGATION}

        # programmatic navigation (quick access / cross-page links)
        target = st.session_state.pop("ss_nav_target", None)
        if target in names:
            st.session_state["ss_nav_radio"] = f"{icons[target]}  {target}"
        if st.session_state.get("ss_nav_radio") not in [f"{icons[n]}  {n}" for n in names]:
            st.session_state["ss_nav_radio"] = f"{icons[names[0]]}  {names[0]}"

        current_label = st.session_state["ss_nav_radio"]
        current_page = current_label.split("  ", 1)[-1].strip()

        selected = render_sidebar(
            current=current_page,
            ai_available=self.ai.available,
            demo_mode=self.settings.demo_mode,
        )

        page_fn = PAGES.get(selected, PAGES[names[0]])
        try:
            page_fn(self)
        except Exception as exc:  # noqa: BLE001 - top-level safety net
            st.error(f"Something went wrong on this page: {exc}")
            st.caption("Your data is safe. Try refreshing or another page.")

    # ------------------------------------------------------------------
    def render(self) -> None:
        self.run()
