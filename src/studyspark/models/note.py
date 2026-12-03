"""Note and Subject models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from studyspark.constants import SOURCE_MANUAL
from studyspark.utils.time import utc_now_iso
from studyspark.utils.text import count_words


@dataclass
class Subject:
    """A subject that groups notes."""

    id: int | None = None
    name: str = "General"
    description: str = ""
    color: str = "#6C5CE7"
    created_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.name = (self.name or "General").strip() or "General"

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "color": self.color,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row: Any) -> "Subject":
        data = dict(row)
        return cls(
            id=data.get("id"),
            name=data.get("name", "General"),
            description=data.get("description", "") or "",
            color=data.get("color", "#6C5CE7") or "#6C5CE7",
            created_at=data.get("created_at", utc_now_iso()),
        )


@dataclass
class Note:
    """A study note."""

    id: int | None = None
    title: str = ""
    content: str = ""
    subject_id: int | None = None
    topic: str = ""
    source_type: str = SOURCE_MANUAL
    source_filename: str = ""
    word_count: int = 0
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def __post_init__(self) -> None:
        self.title = (self.title or "").strip()
        if self.word_count <= 0:
            self.word_count = count_words(self.content)

    # ------------------------------------------------------------------
    def validate(self) -> None:
        """Raise ``ValueError`` if the note is invalid."""
        if not self.title.strip():
            raise ValueError("Note title cannot be empty.")
        if not self.content.strip():
            raise ValueError("Note content cannot be empty.")

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "subject_id": self.subject_id,
            "topic": self.topic,
            "source_type": self.source_type,
            "source_filename": self.source_filename,
            "word_count": self.word_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_row(cls, row: Any) -> "Note":
        data = dict(row)
        return cls(
            id=data.get("id"),
            title=data.get("title", ""),
            content=data.get("content", ""),
            subject_id=data.get("subject_id"),
            topic=data.get("topic", "") or "",
            source_type=data.get("source_type", SOURCE_MANUAL) or SOURCE_MANUAL,
            source_filename=data.get("source_filename", "") or "",
            word_count=data.get("word_count", 0) or 0,
            created_at=data.get("created_at", utc_now_iso()),
            updated_at=data.get("updated_at", utc_now_iso()),
        )
