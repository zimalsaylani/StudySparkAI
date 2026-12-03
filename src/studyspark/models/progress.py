"""LearningProgress model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from studyspark.utils.time import utc_now_iso


@dataclass
class LearningProgress:
    """A recorded progress metric snapshot."""

    id: int | None = None
    subject: str = "General"
    topic: str = ""
    metric: str = ""
    value: float = 0.0
    recorded_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "subject": self.subject,
            "topic": self.topic,
            "metric": self.metric,
            "value": self.value,
            "recorded_at": self.recorded_at,
        }

    @classmethod
    def from_row(cls, row: Any) -> "LearningProgress":
        data = dict(row)
        return cls(
            id=data.get("id"),
            subject=data.get("subject", "General") or "General",
            topic=data.get("topic", "") or "",
            metric=data.get("metric", "") or "",
            value=data.get("value", 0.0) or 0.0,
            recorded_at=data.get("recorded_at", utc_now_iso()),
        )
