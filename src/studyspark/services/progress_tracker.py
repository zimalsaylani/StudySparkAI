"""ProgressTracker — learning analytics computed from persisted data."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from studyspark.ai import demo
from studyspark.ai.gemini_service import AIService
from studyspark.ai.prompts import weak_topic_recommendation_prompt
from studyspark.constants import WEAK_TOPIC_THRESHOLD
from studyspark.database.db_manager import DatabaseManager
from studyspark.utils.time import date_only


class ProgressTracker:
    """Compute dashboards, performance, weak topics, recommendations."""

    def __init__(self, db: DatabaseManager, ai: AIService | None = None) -> None:
        self.db = db
        self.ai = ai

    # ------------------------------------------------------------------
    # Overview metrics
    # ------------------------------------------------------------------
    def overview(self) -> dict[str, Any]:
        total_notes = self.db.count("notes")
        total_flashcards = self.db.count("flashcards")
        total_quizzes = self.db.count("quizzes")
        completed_quizzes = self.db.count("quiz_attempts")
        total_sessions = self.db.count("study_sessions")
        avg_score = self.db.scalar(
            "SELECT COALESCE(AVG(percentage), 0) FROM quiz_attempts", default=0.0
        )
        total_study_seconds = int(
            self.db.scalar("SELECT COALESCE(SUM(duration_seconds), 0) FROM study_sessions", default=0)
        )
        # study time also includes quiz durations + flashcard reviews approximation
        quiz_seconds = int(
            self.db.scalar("SELECT COALESCE(SUM(duration_seconds), 0) FROM quiz_attempts", default=0)
        )
        known_cards = int(
            self.db.scalar("SELECT COUNT(*) FROM flashcards WHERE status = 'known'", default=0)
        )
        return {
            "total_notes": total_notes,
            "total_flashcards": total_flashcards,
            "total_quizzes": total_quizzes,
            "completed_quizzes": completed_quizzes,
            "average_quiz_score": round(float(avg_score or 0.0), 1),
            "total_study_sessions": total_sessions,
            "total_study_seconds": total_study_seconds + quiz_seconds,
            "total_study_minutes": round((total_study_seconds + quiz_seconds) / 60, 1),
            "known_flashcards": known_cards,
            "flashcard_mastery_percent": round((known_cards / total_flashcards) * 100) if total_flashcards else 0,
            "subjects": self.db.count("subjects"),
        }

    # ------------------------------------------------------------------
    # Activity time series
    # ------------------------------------------------------------------
    def daily_activity(self, days: int = 14) -> list[dict[str, Any]]:
        """Per-day session counts + minutes for the last ``days`` days."""
        today = datetime.now(timezone.utc).date()
        start = today - timedelta(days=days - 1)
        rows = self.db.query(
            """SELECT substr(started_at, 1, 10) AS day,
                      COUNT(*) AS sessions,
                      COALESCE(SUM(duration_seconds), 0) AS seconds
               FROM study_sessions
               WHERE substr(started_at, 1, 10) >= ?
               GROUP BY day ORDER BY day""",
            (start.isoformat(),),
        )
        by_day = {r["day"]: r for r in rows}

        # include quiz attempts as activity too
        attempt_rows = self.db.query(
            """SELECT substr(completed_at, 1, 10) AS day,
                      COUNT(*) AS quizzes,
                      COALESCE(SUM(duration_seconds), 0) AS seconds
               FROM quiz_attempts
               WHERE substr(completed_at, 1, 10) >= ?
               GROUP BY day ORDER BY day""",
            (start.isoformat(),),
        )
        attempts_by_day = {r["day"]: r for r in attempt_rows}

        series: list[dict[str, Any]] = []
        cursor = start
        while cursor <= today:
            key = cursor.isoformat()
            s = by_day.get(key)
            a = attempts_by_day.get(key)
            sessions = int(s["sessions"]) if s else 0
            quizzes = int(a["quizzes"]) if a else 0
            seconds = (int(s["seconds"]) if s else 0) + (int(a["seconds"]) if a else 0)
            series.append({
                "date": key,
                "sessions": sessions,
                "quizzes": quizzes,
                "activity": sessions + quizzes,
                "minutes": round(seconds / 60, 1),
            })
            cursor += timedelta(days=1)
        return series

    def weekly_activity(self, weeks: int = 8) -> list[dict[str, Any]]:
        """Per-week totals for the last ``weeks`` weeks."""
        daily = self.daily_activity(days=weeks * 7)
        buckets: dict[str, dict[str, Any]] = {}
        for entry in daily:
            d = date.fromisoformat(entry["date"])
            iso = d.isocalendar()
            week_key = f"{iso.year}-W{iso.week:02d}"
            bucket = buckets.setdefault(week_key, {"week": week_key, "sessions": 0, "quizzes": 0, "minutes": 0.0, "activity": 0})
            bucket["sessions"] += entry["sessions"]
            bucket["quizzes"] += entry["quizzes"]
            bucket["minutes"] = round(bucket["minutes"] + entry["minutes"], 1)
            bucket["activity"] += entry["activity"]
        return [buckets[k] for k in sorted(buckets)]

    # ------------------------------------------------------------------
    # Quiz performance
    # ------------------------------------------------------------------
    def quiz_performance(self, limit: int | None = None) -> list[dict[str, Any]]:
        sql = """
            SELECT a.id, a.quiz_id, q.title, q.topic, q.difficulty,
                   a.percentage, a.correct_count, a.total, a.duration_seconds,
                   a.completed_at
            FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id
            ORDER BY a.completed_at ASC, a.id ASC
        """
        rows = [dict(r) for r in self.db.query(sql)]
        if limit:
            rows = rows[-int(limit):]
        return rows

    def completed_quizzes(self, limit: int | None = None) -> list[dict[str, Any]]:
        return list(reversed(self.quiz_performance(limit=limit)))

    def subject_wise_performance(self) -> list[dict[str, Any]]:
        """Average score per subject (joined via notes)."""
        rows = self.db.query(
            """SELECT COALESCE(s.name, 'General') AS subject,
                      COUNT(a.id) AS attempts,
                      ROUND(AVG(a.percentage), 1) AS average_score,
                      MAX(a.percentage) AS best_score,
                      MIN(a.percentage) AS worst_score
               FROM quiz_attempts a
               JOIN quizzes q ON q.id = a.quiz_id
               LEFT JOIN notes n ON n.id = q.note_id
               LEFT JOIN subjects s ON s.id = n.subject_id
               GROUP BY subject ORDER BY average_score DESC"""
        )
        return [dict(r) for r in rows]

    def topic_wise_performance(self) -> list[dict[str, Any]]:
        """Average score per quiz topic."""
        rows = self.db.query(
            """SELECT COALESCE(NULLIF(q.topic, ''), 'General') AS topic,
                      COUNT(a.id) AS attempts,
                      ROUND(AVG(a.percentage), 1) AS average_score
               FROM quiz_attempts a JOIN quizzes q ON q.id = a.quiz_id
               GROUP BY topic ORDER BY average_score ASC"""
        )
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Weak topics + recommendations
    # ------------------------------------------------------------------
    def weak_topics(self, threshold: float = WEAK_TOPIC_THRESHOLD) -> list[dict[str, Any]]:
        """Topics whose average score is below threshold (or repeatedly missed)."""
        weak = [
            t for t in self.topic_wise_performance()
            if (t["average_score"] or 0) < threshold
        ]
        # also include topics from incorrect answers inside attempts
        missed = self._missed_answer_topics(threshold=threshold)
        seen = {w["topic"].lower() for w in weak}
        for m in missed:
            if m["topic"].lower() not in seen:
                weak.append(m)
                seen.add(m["topic"].lower())
        weak.sort(key=lambda w: w["average_score"])
        return weak

    def _missed_answer_topics(self, threshold: float) -> list[dict[str, Any]]:
        """Aggregate per-answer 'topic' fields from attempts where answer was wrong."""
        import json

        rows = self.db.query("SELECT answers FROM quiz_attempts")
        topic_stats: dict[str, list[bool]] = {}
        for r in rows:
            try:
                answers = json.loads(r["answers"] or "[]")
            except json.JSONDecodeError:
                continue
            for ans in answers:
                topic = (ans.get("topic") or "").strip()
                if not topic:
                    continue
                topic_stats.setdefault(topic, []).append(bool(ans.get("correct")))
        out: list[dict[str, Any]] = []
        for topic, results in topic_stats.items():
            total = len(results)
            correct = sum(1 for x in results if x)
            avg = round((correct / total) * 100, 1) if total else 0.0
            if avg < threshold:
                out.append({"topic": topic, "attempts": total, "average_score": avg})
        return out

    def recommendations(self) -> list[str]:
        """Personalized practice recommendations (AI if available, else offline)."""
        weak = [w["topic"] for w in self.weak_topics()]
        ov = self.overview()

        # flashcard recommendations
        needs = int(self.db.scalar("SELECT COUNT(*) FROM flashcards WHERE status = 'needs_practice'", default=0))
        stats_summary = (
            f"average_quiz_score={ov['average_quiz_score']}, "
            f"completed_quizzes={ov['completed_quizzes']}, "
            f"total_notes={ov['total_notes']}, "
            f"flashcards_needs_practice={needs}, "
            f"flashcard_mastery={ov['flashcard_mastery_percent']}%"
        )

        if self.ai is not None and self.ai.available:
            try:
                raw = self.ai.generate_json(
                    weak_topic_recommendation_prompt(weak, stats_summary), max_output_tokens=512
                )
                if isinstance(raw, dict) and isinstance(raw.get("recommendations"), list):
                    recs = [str(r).strip() for r in raw["recommendations"] if str(r).strip()]
                    if recs:
                        return recs
            except Exception:
                pass

        recs = demo.demo_recommendations(weak)
        if needs:
            recs.append(f"Review {needs} flashcard(s) marked 'Need Practice'.")
        return recs

    # ------------------------------------------------------------------
    # Learning progress snapshots
    # ------------------------------------------------------------------
    def record_progress(self, subject: str, topic: str, metric: str, value: float) -> int:
        from studyspark.utils.time import utc_now_iso

        return self.db.execute(
            """INSERT INTO learning_progress (subject, topic, metric, value, recorded_at)
               VALUES (?, ?, ?, ?, ?)""",
            (subject or "General", topic or "", metric, float(value), utc_now_iso()),
        )

    def snapshot_overview(self) -> None:
        """Persist current overview metrics into learning_progress."""
        ov = self.overview()
        for metric in ("average_quiz_score", "total_study_minutes", "completed_quizzes", "flashcard_mastery_percent"):
            self.record_progress("General", "", metric, float(ov.get(metric, 0) or 0))

    def progress_history(self, metric: str, days: int = 30) -> list[dict[str, Any]]:
        rows = self.db.query(
            """SELECT substr(recorded_at, 1, 10) AS day, value, recorded_at
               FROM learning_progress WHERE metric = ?
               ORDER BY recorded_at ASC""",
            (metric,),
        )
        return [dict(r) for r in rows]

    # ------------------------------------------------------------------
    # Recent activity feed
    # ------------------------------------------------------------------
    def recent_activities(self, limit: int = 10) -> list[dict[str, Any]]:
        """Unified recent activity across notes, quizzes, flashcards, sessions."""
        events: list[dict[str, Any]] = []

        for r in self.db.query("SELECT id, title, created_at, source_type FROM notes ORDER BY created_at DESC LIMIT ?", (limit,)):
            events.append({"kind": "note", "icon": "📝", "title": f"Added note: {r['title']}",
                           "at": r["created_at"], "detail": r["source_type"]})
        for r in self.db.query(
            """SELECT a.completed_at, a.percentage, q.title FROM quiz_attempts a
               JOIN quizzes q ON q.id = a.quiz_id ORDER BY a.completed_at DESC LIMIT ?""", (limit,)):
            events.append({"kind": "quiz", "icon": "🧠", "title": f"Quiz: {r['title']}",
                           "at": r["completed_at"], "detail": f"{r['percentage']}% score"})
        for r in self.db.query("SELECT created_at, front FROM flashcards ORDER BY created_at DESC LIMIT ?", (limit,)):
            events.append({"kind": "flashcard", "icon": "🎴", "title": f"Flashcard: {r['front'][:50]}",
                           "at": r["created_at"], "detail": ""})
        for r in self.db.query(
            "SELECT started_at, activity, subject, duration_seconds FROM study_sessions ORDER BY started_at DESC LIMIT ?", (limit,)):
            events.append({"kind": "session", "icon": "⏱️", "title": f"Study session: {r['activity']}",
                           "at": r["started_at"], "detail": f"{r['subject'] or ''} {round((r['duration_seconds'] or 0)/60,1)}m"})

        events.sort(key=lambda e: e["at"] or "", reverse=True)
        return events[:limit]
