"""FlashcardManager — generate, persist, review, track flashcards."""

from __future__ import annotations

from typing import Any

from studyspark.ai import demo, prompts, schemas
from studyspark.ai.gemini_service import AIService, AINotConfiguredError, AIServiceError
from studyspark.constants import CARD_KNOWN, CARD_NEEDS_PRACTICE, CARD_NEW
from studyspark.database.db_manager import DatabaseManager
from studyspark.models.flashcard import Flashcard
from studyspark.utils.text import truncate
from studyspark.utils.time import utc_now_iso
from studyspark.utils.validation import clamp_int

VALID_STATUSES = (CARD_NEW, CARD_KNOWN, CARD_NEEDS_PRACTICE)


class FlashcardManager:
    """CRUD + AI generation + progress tracking for flashcards."""

    def __init__(self, ai: AIService, db: DatabaseManager) -> None:
        self.ai = ai
        self.db = db

    # ------------------------------------------------------------------
    # AI generation
    # ------------------------------------------------------------------
    def generate_flashcards(
        self,
        text: str,
        num_cards: int = 8,
        note_id: int | None = None,
        topic: str = "",
        subject: str = "",
        persist: bool = False,
    ) -> list[Flashcard]:
        """Generate flashcards from text. Falls back to offline demo."""
        text = (text or "").strip()
        if not text:
            raise ValueError("Cannot generate flashcards from empty text.")
        num_cards = clamp_int(num_cards, 1, 40)
        trimmed = truncate(text, 24000)

        if self.ai.available:
            try:
                raw = self.ai.generate_json(
                    prompts.flashcard_prompt(trimmed, num_cards, topic, subject),
                    max_output_tokens=4096,
                )
                validated = schemas.validate_flashcards_payload(raw)
                raw_cards = validated
            except (AINotConfiguredError, AIServiceError, ValueError):
                raw_cards = demo.demo_flashcards(trimmed, num_cards, topic, subject)
        else:
            raw_cards = demo.demo_flashcards(trimmed, num_cards, topic, subject)

        cards = [
            Flashcard(
                note_id=note_id,
                front=c["front"],
                back=c["back"],
                topic=c.get("topic", topic),
                subject=subject,
            )
            for c in raw_cards[:num_cards]
        ]
        if persist:
            for c in cards:
                c.id = self.create_card(c)
        return cards

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def create_card(self, card: Flashcard) -> int:
        card.validate()
        return self.db.execute(
            """INSERT INTO flashcards (note_id, front, back, topic, subject, status, review_count, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (card.note_id, card.front, card.back, card.topic, card.subject,
             card.status or CARD_NEW, card.review_count, utc_now_iso()),
        )

    def add_many(self, cards: list[Flashcard]) -> list[int]:
        return [self.create_card(c) for c in cards]

    def get_card(self, card_id: int) -> Flashcard | None:
        row = self.db.query_one("SELECT * FROM flashcards WHERE id = ?", (card_id,))
        return Flashcard.from_row(row) if row else None

    def list_cards(
        self,
        note_id: int | None = None,
        status: str | None = None,
        subject: str | None = None,
        topic: str | None = None,
        search: str | None = None,
    ) -> list[Flashcard]:
        sql = "SELECT * FROM flashcards WHERE 1=1"
        params: list[Any] = []
        if note_id is not None:
            sql += " AND note_id = ?"
            params.append(note_id)
        if status:
            sql += " AND status = ?"
            params.append(status)
        if subject:
            sql += " AND subject = ?"
            params.append(subject)
        if topic:
            sql += " AND topic LIKE ?"
            params.append(f"%{topic}%")
        if search:
            sql += " AND (front LIKE ? OR back LIKE ? OR topic LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like])
        sql += " ORDER BY created_at DESC, id DESC"
        return [Flashcard.from_row(r) for r in self.db.query(sql, params)]

    def update_card(self, card_id: int, front: str | None = None, back: str | None = None,
                    topic: str | None = None, subject: str | None = None) -> Flashcard:
        current = self.get_card(card_id)
        if current is None:
            raise ValueError(f"Flashcard {card_id} not found.")
        new_front = current.front if front is None else front.strip()
        new_back = current.back if back is None else back.strip()
        tmp = Flashcard(front=new_front, back=new_back)
        tmp.validate()
        self.db.execute(
            "UPDATE flashcards SET front = ?, back = ?, topic = ?, subject = ? WHERE id = ?",
            (new_front, new_back,
             current.topic if topic is None else topic.strip(),
             current.subject if subject is None else subject.strip(), card_id),
        )
        updated = self.get_card(card_id)
        assert updated is not None
        return updated

    def delete_card(self, card_id: int) -> bool:
        existed = self.get_card(card_id) is not None
        self.db.execute("DELETE FROM flashcards WHERE id = ?", (card_id,))
        return existed

    # ------------------------------------------------------------------
    # Review / progress
    # ------------------------------------------------------------------
    def mark_status(self, card_id: int, status: str) -> Flashcard:
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'. Choose from {VALID_STATUSES}.")
        self.db.execute(
            "UPDATE flashcards SET status = ?, review_count = review_count + 1, last_reviewed = ? WHERE id = ?",
            (status, utc_now_iso(), card_id),
        )
        card = self.get_card(card_id)
        assert card is not None
        return card

    def set_status(self, card_id: int, status: str) -> Flashcard:
        return self.mark_status(card_id, status)

    def stats(self, note_id: int | None = None) -> dict[str, int]:
        cards = self.list_cards(note_id=note_id)
        total = len(cards)
        known = sum(1 for c in cards if c.status == CARD_KNOWN)
        needs = sum(1 for c in cards if c.status == CARD_NEEDS_PRACTICE)
        new = sum(1 for c in cards if c.status == CARD_NEW)
        reviews = sum(c.review_count for c in cards)
        return {
            "total": total,
            "known": known,
            "needs_practice": needs,
            "new": new,
            "reviews": reviews,
            "mastery_percent": round((known / total) * 100) if total else 0,
        }

    def total_flashcards(self) -> int:
        return self.db.count("flashcards")
