"""Summarizer — AI summary, key points, definitions, chapter-wise summaries."""

from __future__ import annotations

from typing import Any

from studyspark.ai import demo, prompts, schemas
from studyspark.ai.gemini_service import AIService, AINotConfiguredError, AIServiceError
from studyspark.constants import DEMO_MODEL_TAG, SUMMARY_STYLES
from studyspark.models.note import Note
from studyspark.services.note_manager import NoteManager
from studyspark.utils.text import truncate

SUMMARY_LENGTHS = {
    "short": 800,
    "medium": 1200,
    "detailed": 2000,
}


class Summarizer:
    """Generate and persist study summaries using :class:`AIService`."""

    def __init__(self, ai: AIService, notes: NoteManager) -> None:
        self.ai = ai
        self.notes = notes

    # ------------------------------------------------------------------
    def summarize(
        self,
        text_or_note: str | Note,
        style: str = "medium",
        title: str = "",
    ) -> dict[str, Any]:
        """Return {summary, key_points, definitions, chapters, model, source, style}."""
        if style not in SUMMARY_STYLES:
            style = "medium"

        if isinstance(text_or_note, Note):
            text = text_or_note.content
            title = title or text_or_note.title
            note_id = text_or_note.id
        else:
            text = text_or_note
            note_id = None

        text = (text or "").strip()
        if not text:
            raise ValueError("Cannot summarize empty text.")

        trimmed = truncate(text, 24000)
        result: dict[str, Any]

        if self.ai.available:
            try:
                raw = self.ai.generate_json(
                    prompts.summary_prompt(trimmed, style, title),
                    max_output_tokens=SUMMARY_LENGTHS[style],
                )
                validated = schemas.validate_summary_payload(raw)
                validated["model"] = self.ai.model_tag
                validated["source"] = "gemini"
                result = validated
            except (AINotConfiguredError, AIServiceError, ValueError) as exc:
                # Graceful degradation: fall back to offline demo, surface note.
                fallback = demo.demo_summary(trimmed, style)
                fallback["model"] = DEMO_MODEL_TAG
                fallback["source"] = "demo-fallback"
                fallback["warning"] = f"AI summary unavailable ({exc}); showing offline summary."
                result = fallback
        else:
            result = demo.demo_summary(trimmed, style)
            result["model"] = DEMO_MODEL_TAG
            result["source"] = "demo"

        result["style"] = style
        result["title"] = title
        result["note_id"] = note_id
        return result

    # ------------------------------------------------------------------
    def save_summary(self, result: dict[str, Any], note_id: int | None = None) -> int:
        """Persist a generated summary to the DB. Returns summary id."""
        return self.notes.save_summary(
            note_id=note_id if note_id is not None else result.get("note_id"),
            summary=result["summary"],
            style=result.get("style", "medium"),
            title=result.get("title", ""),
            key_points=result.get("key_points", []),
            definitions=result.get("definitions", []),
            chapters=result.get("chapters", []),
            model=result.get("model", ""),
        )

    # ------------------------------------------------------------------
    def list_saved(self, note_id: int | None = None, limit: int | None = None) -> list[dict]:
        return self.notes.list_summaries(note_id=note_id, limit=limit)
