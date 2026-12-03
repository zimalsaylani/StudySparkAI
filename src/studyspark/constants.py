"""Shared constants for StudySpark AI."""

from __future__ import annotations

APP_NAME = "StudySpark AI"
APP_TAGLINE = "Study smarter. Remember longer. Achieve more."
APP_VERSION = "1.0.0"

# --- Navigation (order matters for the sidebar) ----------------------------
NAV_OVERVIEW = "Overview"
NAV_NOTES = "My Notes"
NAV_SUMMARIZER = "AI Summarizer"
NAV_QUIZ = "Quiz Generator"
NAV_FLASHCARDS = "Flashcards"
NAV_CHAT = "AI Study Chat"
NAV_PROGRESS = "My Progress"
NAV_SETTINGS = "Settings"

NAVIGATION: list[tuple[str, str]] = [
    (NAV_OVERVIEW, "🏠"),
    (NAV_NOTES, "📝"),
    (NAV_SUMMARIZER, "✨"),
    (NAV_QUIZ, "🧠"),
    (NAV_FLASHCARDS, "🎴"),
    (NAV_CHAT, "💬"),
    (NAV_PROGRESS, "📊"),
    (NAV_SETTINGS, "⚙️"),
]

# --- Summarizer styles -----------------------------------------------------
SUMMARY_STYLES = ("short", "medium", "detailed")

# --- Quiz ------------------------------------------------------------------
DIFFICULTY_LEVELS = ("Easy", "Medium", "Hard")
QUESTION_TYPES = ("mcq", "short_answer", "mixed")
MCQ = "mcq"
SHORT_ANSWER = "short_answer"
DEFAULT_NUM_QUESTIONS = 5

# --- Flashcards ------------------------------------------------------------
CARD_NEW = "new"
CARD_KNOWN = "known"
CARD_NEEDS_PRACTICE = "needs_practice"

# --- Study sessions --------------------------------------------------------
ACTIVITY_STUDY = "study"
ACTIVITY_QUIZ = "quiz"
ACTIVITY_FLASHCARDS = "flashcards"
ACTIVITY_READING = "reading"
ACTIVITY_CHAT = "chat"

# --- Source types ----------------------------------------------------------
SOURCE_MANUAL = "manual"
SOURCE_PDF = "pdf"
SOURCE_TXT = "txt"

# --- Demo mode -------------------------------------------------------------
DEMO_MODEL_TAG = "demo-offline"
AI_MODEL_TAG_PREFIX = "gemini"

# --- Weak-topic thresholds -------------------------------------------------
WEAK_TOPIC_THRESHOLD = 60.0  # percentage below which a topic is "weak"
MIN_ATTEMPTS_FOR_WEAK = 1

# --- Limits ----------------------------------------------------------------
MAX_NOTE_CHARS_FOR_AI = 24000
DEFAULT_DAILY_GOAL_MINUTES = 30
