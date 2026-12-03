"""My Progress / Learning Analytics page."""

from __future__ import annotations

import io

import streamlit as st

from studyspark.ui.components import (
    badge,
    empty_state,
    metric_card,
    page_header,
    progress_bar,
    section,
)
from studyspark.utils.time import humanize_duration

PURPLE = "#6D28D9"
PURPLE_LIGHT = "#8B5CF6"
BLUE = "#60A5FA"


def render(app) -> None:
    page_header("My Progress", "Learning analytics, quiz performance, weak-topic detection & recommendations.", icon="📊")

    ov = app.progress.overview()

    # ---- Headline metrics ----
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Study Sessions", ov["total_study_sessions"], icon="⏱️")
    with c2:
        metric_card("Completed Quizzes", ov["completed_quizzes"], icon="🧠")
    with c3:
        metric_card("Average Score", f"{ov['average_quiz_score']}%", icon="🎯")
    with c4:
        metric_card("Study Time", humanize_duration(ov["total_study_seconds"]), icon="🔥")

    progress_bar(ov["average_quiz_score"], "Overall quiz performance")
    st.markdown("<div style='height:.6rem'></div>", unsafe_allow_html=True)

    # ---- Activity charts ----
    section("Daily & weekly study activity", "📅")
    days = st.slider("Days to show", 7, 60, 14, key="prog_days")
    daily = app.progress.daily_activity(days=days)
    _daily_chart(daily)

    wcol, _ = st.columns([3, 1])
    with wcol:
        weekly = app.progress.weekly_activity(weeks=8)
        _weekly_chart(weekly)

    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)

    # ---- Quiz performance ----
    section("Quiz performance", "🎯")
    perfs = app.progress.quiz_performance()
    if not perfs:
        empty_state("No quiz data yet.", icon="🧠", hint="Complete a quiz to see performance trends.")
    else:
        _quiz_trend_chart(perfs)
        left, right = st.columns(2)
        with left:
            section("Subject-wise performance", "🗂️")
            subj = app.progress.subject_wise_performance()
            if subj:
                _subject_chart(subj)
                _table(subj)
            else:
                empty_state("No subject data yet.", icon="🗂️")
        with right:
            section("Topic-wise performance", "🏷️")
            topics = app.progress.topic_wise_performance()
            if topics:
                _table(topics)
            else:
                empty_state("No topic data yet.", icon="🏷️")

    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)

    # ---- Completed quizzes ----
    section("Completed quizzes", "✅")
    completed = app.progress.completed_quizzes(limit=50)
    if not completed:
        empty_state("No completed quizzes.", icon="✅")
    else:
        rows = [{
            "Quiz": c["title"], "Topic": c["topic"], "Difficulty": c["difficulty"],
            "Score %": c["percentage"], "Correct": f"{c['correct_count']}/{c['total']}",
            "Time": f"{c['duration_seconds']}s", "When": str(c["completed_at"])[:16],
        } for c in completed]
        st.dataframe(rows, width="stretch", hide_index=True)
        _export_csv(rows, "quiz_history.csv")

    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)

    # ---- Weak topics + recommendations ----
    wl, wr = st.columns(2)
    with wl:
        section("Weak-topic detection", "⚠️")
        weak = app.progress.weak_topics()
        if not weak:
            st.markdown(badge("No weak topics detected — great job!", "green"), unsafe_allow_html=True)
        else:
            for w in weak[:10]:
                st.markdown(
                    f"<div class='ss-activity'><div class='ss-activity-icon'>⚠️</div>"
                    f"<div><div class='ss-activity-title'>{w['topic']}</div>"
                    f"<div class='ss-activity-meta'>avg {w['average_score']}% · {w.get('attempts',0)} attempt(s)</div></div>"
                    f"<div style='margin-left:auto'>{badge(str(w['average_score'])+'%','red')}</div></div>",
                    unsafe_allow_html=True,
                )
    with wr:
        section("Personalized recommendations", "💡")
        recs = app.progress.recommendations()
        for r in recs:
            st.markdown(f"<div class='ss-kp'><span class='ss-kp-dot'></span><span>{r}</span></div>", unsafe_allow_html=True)

    # ---- Flashcard progress ----
    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)
    section("Flashcard learning progress", "🎴")
    fstats = app.flashcards.stats()
    f1, f2, f3, f4 = st.columns(4)
    f1.metric("Total", fstats["total"]); f2.metric("Known", fstats["known"])
    f3.metric("Need Practice", fstats["needs_practice"]); f4.metric("Reviews", fstats["reviews"])
    progress_bar(fstats["mastery_percent"], "Mastery")

    if st.button("📸 Save progress snapshot", type="primary"):
        app.progress.snapshot_overview()
        st.success("Progress snapshot saved.")


# ----------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------
def _layout(fig, height=320):
    fig.update_layout(
        margin=dict(l=10, r=10, t=20, b=10), height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#1E1B2E"),
        legend=dict(orientation="h", y=1.12, x=0),
        xaxis=dict(gridcolor="#ECE9F5"), yaxis=dict(gridcolor="#ECE9F5"),
    )
    return fig


def _daily_chart(daily: list[dict]) -> None:
    import plotly.graph_objects as go

    if not any(d["activity"] or d["minutes"] for d in daily):
        empty_state("No activity in this period.", icon="📅")
        return
    dates = [d["date"] for d in daily]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=dates, y=[d["minutes"] for d in daily], name="Minutes", marker_color="rgba(96,165,250,.55)"))
    fig.add_trace(go.Scatter(x=dates, y=[d["activity"] for d in daily], name="Activity", mode="lines+markers",
                             yaxis="y2", line=dict(color=PURPLE, width=3)))
    fig.update_layout(yaxis2=dict(overlaying="y", side="right", gridcolor="rgba(0,0,0,0)"))
    st.plotly_chart(_layout(fig), width="stretch", config={"displayModeBar": False})


def _weekly_chart(weekly: list[dict]) -> None:
    import plotly.graph_objects as go

    if not weekly:
        return
    fig = go.Figure(go.Bar(x=[w["week"] for w in weekly], y=[w["minutes"] for w in weekly],
                           marker_color=PURPLE_LIGHT, name="Minutes"))
    fig.update_layout(title="Weekly minutes")
    st.plotly_chart(_layout(fig, 280), width="stretch", config={"displayModeBar": False})


def _quiz_trend_chart(perfs: list[dict]) -> None:
    import plotly.graph_objects as go

    xs = list(range(1, len(perfs) + 1))
    ys = [p["percentage"] for p in perfs]
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=PURPLE, width=3),
                               marker=dict(size=8, color=BLUE), fill="tozeroy", fillcolor="rgba(139,92,246,.12)"))
    fig.update_layout(title="Score trend", yaxis=dict(range=[0, 100], title="%", gridcolor="#ECE9F5"))
    st.plotly_chart(_layout(fig), width="stretch", config={"displayModeBar": False})


def _subject_chart(subj: list[dict]) -> None:
    import plotly.graph_objects as go

    names = [s["subject"] for s in subj]
    scores = [s["average_score"] or 0 for s in subj]
    fig = go.Figure(go.Bar(x=names, y=scores, marker_color=PURPLE_LIGHT))
    fig.update_layout(yaxis=dict(range=[0, 100], title="%", gridcolor="#ECE9F5"))
    st.plotly_chart(_layout(fig, 280), width="stretch", config={"displayModeBar": False})


def _table(rows: list[dict]) -> None:
    st.dataframe(rows, width="stretch", hide_index=True)


def _export_csv(rows: list[dict], filename: str) -> None:
    import csv

    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    st.download_button("⬇️ Export CSV", buf.getvalue(), file_name=filename, mime="text/csv", width="stretch")
