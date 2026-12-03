"""Learning progress calculations + analytics tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def test_overview_empty(progress):
    ov = progress.overview()
    assert ov["total_notes"] == 0
    assert ov["completed_quizzes"] == 0
    assert ov["average_quiz_score"] == 0.0
    assert ov["total_study_seconds"] == 0


def test_overview_counts(notes, quiz, progress, db):
    notes.create_note("N", "some content here", subject="Science")
    q = quiz.generate_quiz("alpha beta gamma delta epsilon zeta", num_questions=1, question_type="mcq", persist=True)
    quiz.record_attempt(q.id, {str(q.questions[0].id): q.questions[0].correct_answer}, duration_seconds=10)
    ov = progress.overview()
    assert ov["total_notes"] == 1
    assert ov["completed_quizzes"] == 1
    assert ov["average_quiz_score"] == 100.0


def test_daily_activity_length(progress):
    series = progress.daily_activity(days=14)
    assert len(series) == 14
    assert all("date" in d and "minutes" in d for d in series)
    # contiguous dates
    dates = [d["date"] for d in series]
    assert dates == sorted(dates)


def test_daily_activity_reflects_sessions(progress, sessions):
    sessions.record_session(activity="study", duration_seconds=600, subject="X")
    series = progress.daily_activity(days=7)
    assert sum(d["minutes"] for d in series) >= 10.0
    assert sum(d["activity"] for d in series) >= 1


def test_weekly_activity(progress):
    weekly = progress.weekly_activity(weeks=4)
    assert isinstance(weekly, list)


def test_quiz_performance(quiz, progress):
    q = quiz.generate_quiz("alpha beta gamma delta", num_questions=1, question_type="mcq", topic="T", persist=True)
    quiz.record_attempt(q.id, {str(q.questions[0].id): "wrong"}, duration_seconds=5)
    perfs = progress.quiz_performance()
    assert len(perfs) == 1 and perfs[0]["percentage"] == 0.0
    completed = progress.completed_quizzes()
    assert len(completed) == 1


def test_weak_topic_detection(quiz, progress):
    # create two attempts on topic "Physics" with 0% score
    for _ in range(2):
        q = quiz.generate_quiz("force mass acceleration energy motion", num_questions=1,
                               question_type="mcq", topic="Physics", persist=True)
        quiz.record_attempt(q.id, {str(q.questions[0].id): "definitely wrong"})
    weak = progress.weak_topics()
    topics = [w["topic"].lower() for w in weak]
    assert any("physics" in t for t in topics)


def test_recommendations_present(progress):
    recs = progress.recommendations()
    assert isinstance(recs, list) and len(recs) >= 1


def test_subject_wise_performance(quiz, progress, notes):
    note = notes.create_note("N", "content here", subject="Mathematics")
    q = quiz.generate_quiz("alpha beta gamma", num_questions=1, question_type="mcq",
                           note_id=note.id, persist=True)
    quiz.record_attempt(q.id, {str(q.questions[0].id): q.questions[0].correct_answer})
    subj = progress.subject_wise_performance()
    names = [s["subject"] for s in subj]
    assert "Mathematics" in names


def test_record_and_history_progress(progress):
    progress.record_progress("Science", "Cells", "quiz_average", 75.0)
    hist = progress.progress_history("quiz_average")
    assert len(hist) == 1 and hist[0]["value"] == 75.0


def test_snapshot_overview(progress):
    progress.snapshot_overview()
    assert len(progress.progress_history("average_quiz_score")) >= 1


def test_recent_activities(progress, notes, sessions):
    notes.create_note("N", "content")
    sessions.record_session(activity="study", duration_seconds=60)
    events = progress.recent_activities(limit=5)
    assert len(events) >= 1
    assert events == sorted(events, key=lambda e: e["at"] or "", reverse=True)


def test_study_session_manager(sessions):
    sid = sessions.start_session(activity="study", subject="X")
    assert sid > 0
    ended = sessions.end_session(sid)
    assert ended is not None and ended.duration_seconds >= 0
    assert sessions.total_sessions() == 1
    rid = sessions.record_session(activity="quiz", duration_seconds=120, subject="Y")
    assert sessions.total_study_seconds() >= 120
    assert sessions.list_sessions(activity="quiz")[0].id == rid
