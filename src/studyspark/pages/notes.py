"""My Notes page — CRUD, PDF/TXT upload, subjects/topics."""

from __future__ import annotations

import streamlit as st

from studyspark.ui.components import badge, empty_state, metric_card, page_header, section
from studyspark.utils.text import truncate

SOURCE_ICON = {"manual": "✍️", "pdf": "📕", "txt": "📄"}


def render(app) -> None:
    page_header("My Notes", "Capture, organize, and manage your study material.", icon="📝")

    notes = app.notes
    subjects = notes.list_subjects()
    subject_names = [s.name for s in subjects]

    total = notes.total_notes()
    words = sum(n.word_count for n in notes.list_notes())
    c1, c2, c3 = st.columns(3)
    with c1:
        metric_card("Total Notes", total, icon="📝")
    with c2:
        metric_card("Subjects", len(subjects), icon="🗂️")
    with c3:
        metric_card("Total Words", f"{words:,}", icon="🔤")

    tab_add, tab_library = st.tabs(["➕ Add Notes", "📚 Library"])

    # ---------------- Add ----------------
    with tab_add:
        col_upload, col_manual = st.columns(2)
        with col_upload:
            section("Upload PDF or TXT", "📎")
            with st.form("upload_form", clear_on_submit=True):
                uploads = st.file_uploader(
                    "Choose PDF or TXT files", type=["pdf", "txt", "md"],
                    accept_multiple_files=True,
                )
                subject_choice = st.selectbox("Subject", subject_names + ["➕ New subject…"], key="up_subject")
                new_subject = st.text_input("New subject name", key="up_new_subject")
                topic = st.text_input("Topic (optional)", key="up_topic")
                submitted = st.form_submit_button("Import & extract text", type="primary", width="stretch")
                if submitted:
                    if not uploads:
                        st.warning("Please choose at least one file.")
                    else:
                        subj = new_subject.strip() if subject_choice == "➕ New subject…" else subject_choice
                        _import_uploads(app, uploads, subj or "General", topic)
                        st.rerun()

        with col_manual:
            section("Add note manually", "✍️")
            with st.form("manual_form", clear_on_submit=True):
                title = st.text_input("Title", placeholder="e.g. Photosynthesis")
                content = st.text_area("Content", height=170, placeholder="Paste or type your study notes…")
                msub = st.selectbox("Subject", subject_names + ["➕ New subject…"], key="man_subject")
                mnew = st.text_input("New subject name", key="man_new_subject")
                mtopic = st.text_input("Topic (optional)", key="man_topic")
                if st.form_submit_button("Save note", type="primary", width="stretch"):
                    subj = mnew.strip() if msub == "➕ New subject…" else msub
                    if not title.strip() or not content.strip():
                        st.warning("Title and content are required.")
                    else:
                        try:
                            notes.create_note(title, content, subject=subj or "General", topic=mtopic)
                            app.sessions.record_session(activity="study", subject=subj or "General",
                                                        topic=mtopic, duration_seconds=30)
                            st.success(f"Note '{title}' saved.")
                            st.rerun()
                        except ValueError as exc:
                            st.error(str(exc))

    # ---------------- Library ----------------
    with tab_library:
        section("Your library", "📚")
        f1, f2, f3 = st.columns([2, 2, 2])
        with f1:
            search = st.text_input("Search", placeholder="Search title or content…", key="lib_search")
        with f2:
            subj_filter = st.selectbox("Filter by subject", ["All"] + subject_names, key="lib_subj")
        with f3:
            sort_label = st.selectbox("Sort", ["Recently updated", "Title A→Z", "Most words"], key="lib_sort")

        subject_id = None
        if subj_filter != "All":
            subject_id = next((s.id for s in subjects if s.name == subj_filter), None)

        items = notes.list_notes(subject_id=subject_id, search=search or None)
        if sort_label == "Title A→Z":
            items.sort(key=lambda n: n.title.lower())
        elif sort_label == "Most words":
            items.sort(key=lambda n: n.word_count, reverse=True)

        if not items:
            empty_state("No notes found.", icon="📭", hint="Add a note or upload a document above.")
        else:
            st.caption(f"{len(items)} note(s)")
            for note in items:
                _render_note_card(app, note)


def _import_uploads(app, uploads, subject: str, topic: str) -> None:
    ok, failed = 0, 0
    for up in uploads:
        try:
            data = up.read()
            app.notes.import_file(up.name, data, subject=subject, topic=topic)
            ok += 1
        except Exception as exc:  # noqa: BLE001 - surface to user
            failed += 1
            st.error(f"Could not import '{up.name}': {exc}")
    if ok:
        app.sessions.record_session(activity="reading", subject=subject, topic=topic, duration_seconds=45 * ok)
        st.success(f"Imported {ok} file(s)." + (f" {failed} failed." if failed else ""))


def _render_note_card(app, note) -> None:
    notes = app.notes
    subj_name = notes.subject_name(note.subject_id)
    icon = SOURCE_ICON.get(note.source_type, "📝")
    with st.expander(f"{icon}  {note.title}  ·  {subj_name}  ·  {note.word_count} words"):
        st.markdown(
            badge(subj_name) + " " + badge(note.source_type, "blue")
            + (f" {badge(note.topic, 'green')}" if note.topic else ""),
            unsafe_allow_html=True,
        )
        st.caption(f"Created {note.created_at} · Updated {note.updated_at}"
                   + (f" · Source: {note.source_filename}" if note.source_filename else ""))

        view, edit = st.tabs(["👁 View", "✏️ Edit"])
        with view:
            st.write(truncate(note.content, 4000) if len(note.content) > 4000 else note.content)
            if len(note.content) > 4000:
                st.caption("(preview truncated)")
            bcol1, bcol2, bcol3 = st.columns(3)
            if bcol1.button("✨ Summarize", key=f"sum_{note.id}", width="stretch"):
                st.session_state["ss_nav_target"] = "AI Summarizer"
                st.session_state["ss_picked_note"] = note.id
                st.rerun()
            if bcol2.button("🧠 Make quiz", key=f"quiz_{note.id}", width="stretch"):
                st.session_state["ss_nav_target"] = "Quiz Generator"
                st.session_state["ss_picked_note"] = note.id
                st.rerun()
            if bcol3.button("🎴 Flashcards", key=f"fc_{note.id}", width="stretch"):
                st.session_state["ss_nav_target"] = "Flashcards"
                st.session_state["ss_picked_note"] = note.id
                st.rerun()

        with edit:
            subjects = notes.list_subjects()
            subj_names = [s.name for s in subjects]
            with st.form(f"edit_{note.id}"):
                new_title = st.text_input("Title", value=note.title, key=f"t_{note.id}")
                new_content = st.text_area("Content", value=note.content, height=200, key=f"c_{note.id}")
                cur_subj = subj_name if subj_name in subj_names else (subj_names[0] if subj_names else "General")
                new_subj = st.selectbox("Subject", subj_names, index=subj_names.index(cur_subj) if subj_names else 0, key=f"s_{note.id}")
                new_topic = st.text_input("Topic", value=note.topic, key=f"tp_{note.id}")
                colA, colB = st.columns(2)
                save = colA.form_submit_button("Save changes", type="primary", width="stretch")
                delete = colB.form_submit_button("🗑 Delete note", width="stretch")
                if save:
                    try:
                        notes.update_note(note.id, title=new_title, content=new_content, subject=new_subj, topic=new_topic)
                        st.success("Note updated.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
                if delete:
                    notes.delete_note(note.id)
                    st.success("Note deleted.")
                    st.rerun()
