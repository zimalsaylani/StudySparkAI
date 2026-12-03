"""Flashcard model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from studyspark.constants import CARD_NEW
from studyspark.utils.time import utc_now_iso


@dataclass
class Flashcard:
    """A spaced-repetition-style flashcard."""

    id: int | None = None
    note_id: int | None = None
    front: str = ""
    back: str = ""
    topic: str = ""
    subject: str = ""
    status: str = CARD_NEW
    review_count: int = 0
    last_reviewed: str | None = None
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.front = (self.front or "").strip()
        self.back = (self.back or "").strip()

    def validate(self) -> None:
        if not self.front:
            raise ValueError("Flashcard front cannot be empty.")
        if not self.back:
            raise ValueError("Flashcard back cannot be empty.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "note_id": self.note_id,
            "front": self.front,
            "back": self.back,
            "topic": self.topic,
            "subject": self.subject,
            "status": self.status,
            "review_count": self.review_count,
            "last_reviewed": self.last_reviewed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row: Any) -> "Flashcard":
        data = dict(row)
        return cls(
            id=data.get("id"),
            note_id=data.get("note_id"),
            front=data.get("front", ""),
            back=data.get("back", ""),
            topic=data.get("topic", "") or "",
            subject=data.get("subject", "") or "",
            status=data.get("status", CARD_NEW) or CARD_NEW,
            review_count=data.get("review_count", 0) or 0,
            last_reviewed=data.get("last_reviewed"),
            created_at=data.get("created_at", utc_now_iso()),
        )
