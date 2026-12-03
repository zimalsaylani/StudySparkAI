"""Flashcards page — generate, flip, mark Known / Need Practice."""

from __future__ import annotations

import streamlit as st

from studyspark.constants import CARD_KNOWN, CARD_NEEDS_PRACTICE, CARD_NEW
from studyspark.ui.components import (
    badge,
    empty_state,
    flashcard_html,
    metric_card,
    page_header,
    progress_bar,
    section,
)
from studyspark.utils.text import count_words

STATUS_LABEL = {CARD_NEW: "New", CARD_KNOWN: "Known", CARD_NEEDS_PRACTICE: "Need Practice"}
STATUS_KIND = {CARD_NEW: "blue", CARD_KNOWN: "green", CARD_NEEDS_PRACTICE: "amber"}


def render(app) -> None:
    page_header("Smart Flashcards", "Auto-generate flip cards, mark Known / Need Practice, track mastery.", icon="🎴")

    fm = app.flashcards
    notes = app.notes.list_notes()

    # ---- Generation ----
    note_options = {"— Paste text instead —": None}
    for n in notes:
        note_options[f"{n.title} ({n.word_count} words)"] = n.id
    picked = st.session_state.get("ss_picked_note")
    default_idx = 0
    if picked is not None:
        for i, k in enumerate(note_options):
            if note_options[k] == picked:
                default_idx = i
                break

    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        choice = st.selectbox("Source note", list(note_options.keys()), index=default_idx, key="fc_note")
    with c2:
        num = st.slider("Cards", 1, 20, 8, key="fc_num")
    with c3:
        topic = st.text_input("Topic", key="fc_topic", placeholder="optional")

    selected_note_id = note_options[choice]
    selected_note = app.notes.get_note(selected_note_id) if selected_note_id is not None else None
    if selected_note is not None:
        source_text = selected_note.content
        st.caption(f"📝 Using **{selected_note.title}** · {count_words(source_text)} words")
    else:
        source_text = st.text_area("Paste study material", height=150, key="fc_text", placeholder="Paste notes…")

    if not app.ai.available:
        st.warning("No Gemini API key — **offline demo mode**. Cards are heuristic. Add a key in Settings.", icon="🟡")

    if st.button("✨ Generate flashcards", type="primary", width="stretch"):
        if not source_text.strip():
            st.warning("Provide notes or pick a note.")
        else:
            try:
                with st.spinner("Creating flashcards…"):
                    subject = app.notes.subject_name(selected_note.subject_id) if selected_note else ""
                    cards = fm.generate_flashcards(
                        source_text, num_cards=num, note_id=selected_note_id,
                        topic=topic or (selected_note.topic if selected_note else ""), subject=subject, persist=True,
                    )
                app.sessions.record_session(activity="flashcards", topic=topic, duration_seconds=45)
                st.success(f"Generated {len(cards)} flashcards.")
                st.session_state["fc_flip_index"] = 0
                st.session_state["fc_flipped"] = False
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not generate flashcards: {exc}")

    st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)

    # ---- Stats ----
    stats = fm.stats()
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        metric_card("Total cards", stats["total"], icon="🎴")
    with s2:
        metric_card("Known", stats["known"], icon="✅")
    with s3:
        metric_card("Need Practice", stats["needs_practice"], icon="🔁")
    with s4:
        metric_card("Mastery", f"{stats['mastery_percent']}%", icon="🏆")
    progress_bar(stats["mastery_percent"], "Mastery")

    # ---- Filters ----
    section("Your deck", "🃏")
    f1, f2, f3 = st.columns(3)
    with f1:
        status_filter = st.selectbox("Filter by status", ["All", "Known", "Need Practice", "New"], key="fc_status")
    with f2:
        search = st.text_input("Search", key="fc_search", placeholder="Search cards…")
    with f3:
        note_filter_opts = {"All notes": None}
        for n in notes:
            note_filter_opts[n.title] = n.id
        note_filter = st.selectbox("Filter by note", list(note_filter_opts.keys()), key="fc_notefilter")

    status_map = {"Known": CARD_KNOWN, "Need Practice": CARD_NEEDS_PRACTICE, "New": CARD_NEW, "All": None}
    cards = fm.list_cards(
        status=status_map[status_filter],
        note_id=note_filter_opts[note_filter],
        search=search or None,
    )

    if not cards:
        empty_state("No flashcards yet.", icon="🎴", hint="Generate a deck above to start.")
        return

    # ---- Flip-through mode ----
    tab_study, tab_grid = st.tabs(["🎯 Study mode", "🗂️ Grid"])
    with tab_study:
        _render_study_mode(app, cards)
    with tab_grid:
        _render_grid(app, cards)


def _render_study_mode(app, cards) -> None:
    if not cards:
        return
    idx = st.session_state.get("fc_flip_index", 0) % len(cards)
    flipped = st.session_state.get("fc_flipped", False)
    card = cards[idx]

    st.caption(f"Card {idx+1} of {len(cards)} · {STATUS_LABEL.get(card.status, card.status)}")
    st.markdown(flashcard_html(card.front, card.back, flipped), unsafe_allow_html=True)

    nav1, nav2, nav3 = st.columns([1, 1, 1])
    if nav1.button("⬅ Prev", width="stretch"):
        st.session_state["fc_flip_index"] = (idx - 1) % len(cards)
        st.session_state["fc_flipped"] = False
        st.rerun()
    if nav2.button("🔄 Flip", type="primary", width="stretch"):
        st.session_state["fc_flipped"] = not flipped
        st.rerun()
    if nav3.button("Next ➡", width="stretch"):
        st.session_state["fc_flip_index"] = (idx + 1) % len(cards)
        st.session_state["fc_flipped"] = False
        st.rerun()

    if flipped:
        k1, k2 = st.columns(2)
        if k1.button("✅ I knew it", type="primary", width="stretch"):
            app.flashcards.mark_status(card.id, CARD_KNOWN)
            app.sessions.record_session(activity="flashcards", duration_seconds=10)
            st.session_state["fc_flip_index"] = (idx + 1) % len(cards)
            st.session_state["fc_flipped"] = False
            st.rerun()
        if k2.button("🔁 Need practice", width="stretch"):
            app.flashcards.mark_status(card.id, CARD_NEEDS_PRACTICE)
            st.session_state["fc_flip_index"] = (idx + 1) % len(cards)
            st.session_state["fc_flipped"] = False
            st.rerun()


def _render_grid(app, cards) -> None:
    cols = st.columns(3)
    for i, card in enumerate(cards):
        with cols[i % 3]:
            kind = STATUS_KIND.get(card.status, "blue")
            st.markdown(
                f"<div class='ss-card' style='min-height:150px;margin-bottom:.8rem'>"
                f"<div style='margin-bottom:.5rem'>{badge(STATUS_LABEL.get(card.status, card.status), kind)}</div>"
                f"<div style='font-weight:700;margin-bottom:.4rem'>{card.front}</div>"
                f"<div style='color:var(--ss-muted);font-size:.9rem'>{card.back}</div></div>",
                unsafe_allow_html=True,
            )
            b1, b2 = st.columns(2)
            if b1.button("✅", key=f"k_{card.id}", help="Mark known", width="stretch"):
                app.flashcards.mark_status(card.id, CARD_KNOWN); st.rerun()
            if b2.button("🔁", key=f"p_{card.id}", help="Need practice", width="stretch"):
                app.flashcards.mark_status(card.id, CARD_NEEDS_PRACTICE); st.rerun()
            if st.button("🗑 Delete", key=f"d_{card.id}", width="stretch"):
                app.flashcards.delete_card(card.id); st.rerun()
