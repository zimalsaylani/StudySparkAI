"""StudySessionManager — record and query study sessions."""

from __future__ import annotations

from datetime import datetime, timezone

from studyspark.constants import ACTIVITY_STUDY
from studyspark.database.db_manager import DatabaseManager
from studyspark.models.session import StudySession
from studyspark.utils.time import utc_now_iso


class StudySessionManager:
    """Persist study-time activity."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    # ------------------------------------------------------------------
    def start_session(self, activity: str = ACTIVITY_STUDY, subject: str = "",
                      topic: str = "", note_id: int | None = None) -> int:
        """Begin a session; returns session id. (Duration filled on end.)"""
        now = utc_now_iso()
        return self.db.execute(
            """INSERT INTO study_sessions (activity, subject, topic, duration_seconds, note_id, started_at, created_at)
               VALUES (?, ?, ?, 0, ?, ?, ?)""",
            (activity, subject, topic, note_id, now, now),
        )

    def end_session(self, session_id: int) -> StudySession | None:
        """Close a session, computing duration from started_at."""
        row = self.db.query_one("SELECT * FROM study_sessions WHERE id = ?", (session_id,))
        if not row:
            return None
        started = _parse(row["started_at"])
        now = datetime.now(timezone.utc)
        duration = int(max(0, (now - started).total_seconds())) if started else 0
        self.db.execute(
            "UPDATE study_sessions SET ended_at = ?, duration_seconds = ? WHERE id = ?",
            (utc_now_iso(), duration, session_id),
        )
        updated = self.db.query_one("SELECT * FROM study_sessions WHERE id = ?", (session_id,))
        return StudySession.from_row(updated) if updated else None

    def record_session(
        self,
        activity: str = ACTIVITY_STUDY,
        duration_seconds: int = 0,
        subject: str = "",
        topic: str = "",
        note_id: int | None = None,
        started_at: str | None = None,
    ) -> int:
        """Record a completed session in one call."""
        now = utc_now_iso()
        started = started_at or now
        return self.db.execute(
            """INSERT INTO study_sessions
               (activity, subject, topic, duration_seconds, note_id, started_at, ended_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (activity, subject, topic, max(0, int(duration_seconds)), note_id, started, now, now),
        )

    # ------------------------------------------------------------------
    def list_sessions(self, limit: int | None = None, activity: str | None = None) -> list[StudySession]:
        sql = "SELECT * FROM study_sessions"
        params: list = []
        if activity:
            sql += " WHERE activity = ?"
            params.append(activity)
        sql += " ORDER BY started_at DESC, id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return [StudySession.from_row(r) for r in self.db.query(sql, params)]

    def total_sessions(self) -> int:
        return self.db.count("study_sessions")

    def total_study_seconds(self) -> int:
        return int(self.db.scalar("SELECT COALESCE(SUM(duration_seconds), 0) FROM study_sessions", default=0))

    def recent_activities(self, limit: int = 10) -> list[dict]:
        rows = self.db.query(
            """SELECT * FROM (
                   SELECT 'study' AS kind, activity AS label, subject, topic,
                          duration_seconds, started_at AS at, id
                   FROM study_sessions
               ) ORDER BY at DESC, id DESC LIMIT ?""",
            (int(limit),),
        )
        return [dict(r) for r in rows]


def _parse(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        try:
            return datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        except ValueError:
            return None
