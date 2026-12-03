"""AI Summarizer page."""

from __future__ import annotations

import streamlit as st

from studyspark.constants import SUMMARY_STYLES
from studyspark.ui.components import (
    definition_card,
    empty_state,
    key_points,
    page_header,
    section,
    badge,
)
from studyspark.utils.text import count_words

STYLE_LABELS = {"short": "Short", "medium": "Medium", "detailed": "Detailed"}
STYLE_HELP = {
    "short": "2–4 sentences, core idea only.",
    "medium": "One tight paragraph.",
    "detailed": "Thorough, structured, with nuance.",
}


def render(app) -> None:
    page_header("AI Summarizer", "Turn dense notes into clear summaries, key points, definitions & chapter breakdowns.", icon="✨")

    notes = app.notes.list_notes()
    note_options = {"— Paste text instead —": None}
    for n in notes:
        note_options[f"{n.title} ({n.word_count} words)"] = n.id

    # pre-selected note from Notes page
    picked = st.session_state.get("ss_picked_note")
    default_idx = 0
    if picked is not None:
        keys = list(note_options.keys())
        for i, k in enumerate(keys):
            if note_options[k] == picked:
                default_idx = i
                break

    c1, c2 = st.columns([2, 1])
    with c1:
        choice = st.selectbox("Choose a note", list(note_options.keys()), index=default_idx, key="sum_note")
    with c2:
        style = st.radio("Summary style", SUMMARY_STYLES, format_func=lambda s: STYLE_LABELS[s],
                         horizontal=True, key="sum_style", index=1)
    st.caption(STYLE_HELP[style])

    selected_note = None
    selected_note_id = note_options[choice]
    if selected_note_id is not None:
        selected_note = app.notes.get_note(selected_note_id)

    if selected_note is not None:
        text = selected_note.content
        st.caption(f"📝 Using note: **{selected_note.title}** · {count_words(text)} words")
    else:
        text = st.text_area("Paste study material", height=200, key="sum_text",
                            placeholder="Paste any notes, chapter, or article…")

    if app.ai.available:
        st.info("✨ Powered by Google Gemini.", icon="🤖")
    else:
        st.warning("No Gemini API key — using **offline demo mode**. Summaries are heuristic, not AI-generated. "
                   "Add `GEMINI_API_KEY` in Settings for full AI quality.", icon="🟡")

    if st.button("Generate summary", type="primary", width="stretch"):
        if not text.strip():
            st.warning("Please provide some text or pick a note.")
        else:
            try:
                with st.spinner("Generating summary…"):
                    result = app.summarizer.summarize(
                        selected_note if selected_note is not None else text,
                        style=style,
                    )
                st.session_state["last_summary"] = result
                app.sessions.record_session(activity="study", subject="AI Summarizer", duration_seconds=60)
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:  # noqa: BLE001
                st.error(f"Summarization failed: {exc}")

    result = st.session_state.get("last_summary")
    if result:
        _render_summary(app, result)

    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)
    section("Saved summaries", "💾")
    saved = app.summarizer.list_saved(limit=20)
    if not saved:
        empty_state("No saved summaries yet.", icon="💾", hint="Generate a summary and click 'Save summary'.")
    else:
        for s in saved:
            with st.expander(f"📄 {s.get('title') or 'Summary'} · {s.get('style','')} · {s.get('created_at','')[:16]}"):
                st.write(s["summary"])
                kp = s.get("key_points") or []
                if kp:
                    key_points(kp)
                if st.button("🗑 Delete", key=f"del_sum_{s['id']}"):
                    app.notes.delete_summary(s["id"])
                    st.rerun()


def _render_summary(app, result: dict) -> None:
    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    src = result.get("source", "")
    model = result.get("model", "")
    kind = "green" if src == "gemini" else "amber"
    st.markdown(badge(f"source: {src}", kind) + " " + badge(model), unsafe_allow_html=True)
    if result.get("warning"):
        st.warning(result["warning"])

    section("Summary", "📄")
    st.markdown(f"<div class='ss-card'>{result['summary']}</div>", unsafe_allow_html=True)

    a, b = st.columns(2)
    with a:
        section("Key points", "🔑")
        key_points(result.get("key_points", []))
    with b:
        section("Important definitions", "📖")
        defs = result.get("definitions", [])
        if defs:
            for d in defs:
                definition_card(d["term"], d["definition"])
        else:
            empty_state("No explicit definitions found.", icon="📖")

    chapters = result.get("chapters", [])
    section("Chapter-wise summary", "📚")
    if chapters:
        for ch in chapters:
            with st.expander(f"📑 {ch.get('title','Section')}"):
                st.write(ch.get("summary", ""))
    else:
        empty_state("No clear chapters/sections detected.", icon="📚")

    if st.button("💾 Save summary", type="primary"):
        sid = app.summarizer.save_summary(result, note_id=result.get("note_id"))
        st.success(f"Summary saved (id {sid}).")
