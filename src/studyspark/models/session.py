"""StudySession model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from studyspark.constants import ACTIVITY_STUDY
from studyspark.utils.time import utc_now_iso


@dataclass
class StudySession:
    """A recorded study session."""

    id: int | None = None
    activity: str = ACTIVITY_STUDY
    subject: str = ""
    topic: str = ""
    duration_seconds: int = 0
    note_id: int | None = None
    started_at: str = field(default_factory=utc_now_iso)
    ended_at: str | None = None
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "activity": self.activity,
            "subject": self.subject,
            "topic": self.topic,
            "duration_seconds": self.duration_seconds,
            "note_id": self.note_id,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row: Any) -> "StudySession":
        data = dict(row)
        return cls(
            id=data.get("id"),
            activity=data.get("activity", ACTIVITY_STUDY) or ACTIVITY_STUDY,
            subject=data.get("subject", "") or "",
            topic=data.get("topic", "") or "",
            duration_seconds=data.get("duration_seconds", 0) or 0,
            note_id=data.get("note_id"),
            started_at=data.get("started_at", utc_now_iso()),
            ended_at=data.get("ended_at"),
            created_at=data.get("created_at", utc_now_iso()),
        )
