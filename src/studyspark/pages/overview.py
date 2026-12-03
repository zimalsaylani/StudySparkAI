"""Overview / Dashboard page."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from studyspark.constants import NAVIGATION
from studyspark.ui.components import (
    activity_item,
    empty_state,
    feature_tile,
    gradient_banner,
    metric_card,
    progress_bar,
    section,
)
from studyspark.utils.time import humanize_duration

# name -> page key mapping for quick access buttons
_QUICK_ACCESS = [
    ("My Notes", "📝", "Capture & organize"),
    ("AI Summarizer", "✨", "Summaries & key points"),
    ("Quiz Generator", "🧠", "Test your knowledge"),
    ("Flashcards", "🎴", "Flip & memorize"),
    ("AI Study Chat", "💬", "Ask your notes"),
    ("My Progress", "📊", "Analytics & insights"),
]

_PAGE_KEYS = {name for name, _ in NAVIGATION}


def render(app) -> None:
    ov = app.progress.overview()
    name = app.display_name

    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    today = datetime.now().strftime("%A, %B %d, %Y")

    gradient_banner(
        title=f"{greeting}, {name}! 👋",
        subtitle=f"{today} · Let's make today a great study session.",
        icon="📚",
    )

    # ---- Stat cards ----
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Total Notes", ov["total_notes"], icon="📝")
    with c2:
        metric_card("Quizzes Completed", ov["completed_quizzes"], icon="🧠")
    with c3:
        metric_card("Average Score", f"{ov['average_quiz_score']}%", icon="🎯")
    with c4:
        metric_card("Flashcards", ov["total_flashcards"], icon="🎴")

    c5, c6, c7, c8 = st.columns(4)
    with c5:
        metric_card("Study Sessions", ov["total_study_sessions"], icon="⏱️")
    with c6:
        metric_card("Study Time", humanize_duration(ov["total_study_seconds"]), icon="🔥")
    with c7:
        metric_card("Subjects", ov["subjects"], icon="🗂️")
    with c8:
        metric_card("Cards Mastered", f"{ov['flashcard_mastery_percent']}%", icon="✅")

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # ---- Progress visualization ----
    left, right = st.columns([3, 2])
    with left:
        section("Learning progress", "📈")
        daily = app.progress.daily_activity(days=14)
        _render_activity_chart(daily)
    with right:
        section("Flashcard mastery", "🎴")
        mastery = ov["flashcard_mastery_percent"]
        progress_bar(mastery, "Known vs total")
        stats = app.flashcards.stats()
        m1, m2, m3 = st.columns(3)
        m1.metric("Known", stats["known"])
        m2.metric("Practice", stats["needs_practice"])
        m3.metric("New", stats["new"])
        section("Quiz performance", "🎯")
        progress_bar(ov["average_quiz_score"], "Average quiz score")

    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)

    # ---- Recent activities + quick access ----
    a, b = st.columns([3, 2])
    with a:
        section("Recent activities", "🕑")
        events = app.progress.recent_activities(limit=8)
        if events:
            for ev in events:
                meta = (ev.get("detail") or "") + ((" · " + str(ev.get("at", ""))[:16]) if ev.get("at") else "")
                activity_item(ev.get("icon", "•"), ev.get("title", ""), meta)
        else:
            empty_state("No activity yet. Add a note to get started!", icon="🌱",
                        hint="Upload a PDF, write a note, or generate a quiz.")

    with b:
        section("Quick access", "🚀")
        for page_name, icon, desc in _QUICK_ACCESS:
            if st.button(f"{icon}  {page_name}", key=f"quick_{page_name}", width="stretch"):
                st.session_state["ss_nav_target"] = page_name
                st.rerun()
            st.caption(desc)

    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)
    section("Everything you need", "✨")
    cols = st.columns(3)
    tiles = [
        ("AI Summarizer", "Turn dense notes into crisp summaries, key points & definitions.", "✨"),
        ("Quiz Generator", "Auto-generate MCQs & short-answer quizzes with explanations.", "🧠"),
        ("Smart Flashcards", "Flip cards, mark Known / Need Practice, track mastery.", "🎴"),
        ("AI Study Chat", "Context-aware tutor that knows your notes.", "💬"),
        ("Learning Analytics", "Weak-topic detection & personalized recommendations.", "📊"),
        ("Secure & Local", "Your data stays in a local SQLite database.", "🔒"),
    ]
    for i, (title, desc, icon) in enumerate(tiles):
        with cols[i % 3]:
            feature_tile(title, desc, icon)
            st.markdown("<div style='height:.8rem'></div>", unsafe_allow_html=True)


def _render_activity_chart(daily: list[dict]) -> None:
    import plotly.graph_objects as go

    if not any(d["activity"] or d["minutes"] for d in daily):
        empty_state("No study activity in the last 14 days.", icon="📅",
                    hint="Complete a quiz or study session to see your progress.")
        return

    dates = [d["date"] for d in daily]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=dates, y=[d["minutes"] for d in daily], name="Minutes",
                         marker_color="rgba(96,165,250,0.55)"))
    fig.add_trace(go.Scatter(x=dates, y=[d["activity"] for d in daily], name="Activity",
                             mode="lines+markers", yaxis="y2",
                             line=dict(color="#6D28D9", width=3), marker=dict(size=6)))
    fig.update_layout(
        margin=dict(l=10, r=10, t=10, b=10), height=300,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=1.12, x=0),
        yaxis=dict(title="Minutes", gridcolor="#ECE9F5"),
        yaxis2=dict(title="Activity", overlaying="y", side="right", gridcolor="rgba(0,0,0,0)"),
        xaxis=dict(gridcolor="#ECE9F5"),
        font=dict(family="Inter, sans-serif", color="#1E1B2E"),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
