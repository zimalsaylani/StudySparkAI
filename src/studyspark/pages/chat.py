"""AI Study Chat page — Gemini-powered, context-aware tutor."""

from __future__ import annotations

import uuid

import streamlit as st

from studyspark.ai.prompts import chat_system_prompt
from studyspark.constants import MAX_NOTE_CHARS_FOR_AI
from studyspark.ui.components import empty_state, page_header
from studyspark.utils.text import truncate

EXAMPLE_QUESTIONS = [
    "Explain the main idea of my notes in simple terms.",
    "What are the key definitions I should remember?",
    "Quiz me with one question from my notes.",
    "Summarize the hardest concept in 3 bullet points.",
]


def render(app) -> None:
    page_header("AI Study Chat", "Ask questions about your notes. Context-aware, simple explanations, follow-ups.", icon="💬")

    if "chat_session_id" not in st.session_state:
        st.session_state["chat_session_id"] = uuid.uuid4().hex
    session_id = st.session_state["chat_session_id"]

    # ---- Context selection ----
    notes = app.notes.list_notes()
    ctx_col1, ctx_col2 = st.columns([2, 1])
    with ctx_col1:
        options = ["📚 All my notes", "📄 No context (general tutor)"] + [f"📝 {n.title}" for n in notes]
        ctx_choice = st.selectbox("Context", options, key="chat_ctx")
    with ctx_col2:
        if st.button("🧹 Clear conversation", width="stretch"):
            st.session_state["chat_messages"] = []
            st.rerun()

    context, references = _build_context(app, ctx_choice, notes)
    if ctx_choice == "📄 No context (general tutor)":
        st.caption("General tutor mode — answers use model knowledge, not your notes.")
    else:
        st.caption(f"Context loaded · {len(context)} chars" + (f" · refs: {', '.join(references[:5])}" if references else ""))

    if not app.ai.available:
        st.warning(
            "No Gemini API key configured. AI Study Chat needs a `GEMINI_API_KEY`. "
            "Add it in **Settings** / your `.env`. All other features work in demo mode.",
            icon="🔑",
        )

    # ---- History ----
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = _load_history(app, session_id)

    messages = st.session_state["chat_messages"]

    if not messages:
        empty_state("Ask me anything about your notes!", icon="💬",
                    hint="Try a suggestion below or type your own question.")
        st.markdown("<div style='height:.5rem'></div>", unsafe_allow_html=True)
        cols = st.columns(2)
        for i, q in enumerate(EXAMPLE_QUESTIONS):
            if cols[i % 2].button(q, key=f"ex_{i}", width="stretch"):
                _send(app, session_id, q, context, references)
                st.rerun()

    for msg in messages:
        with st.chat_message(msg["role"], avatar="🧑‍🎓" if msg["role"] == "user" else "📚"):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask a question about your notes…")
    if user_input:
        _send(app, session_id, user_input, context, references)
        st.rerun()


def _send(app, session_id: str, user_input: str, context: str, references: list[str]) -> None:
    messages = st.session_state.setdefault("chat_messages", [])
    messages.append({"role": "user", "content": user_input})
    app.db.execute(
        "INSERT INTO chat_messages (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, "user", user_input),
    )

    answer = _answer(app, user_input, context, references, messages)
    messages.append({"role": "assistant", "content": answer})
    app.db.execute(
        "INSERT INTO chat_messages (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, "assistant", answer),
    )
    app.sessions.record_session(activity="chat", duration_seconds=20)


def _answer(app, user_input: str, context: str, references: list[str], messages: list[dict]) -> str:
    """Generate an answer with graceful error handling."""
    if not app.ai.available:
        return ("⚠️ **AI chat is unavailable** because no Gemini API key is configured.\n\n"
                "Add `GEMINI_API_KEY` to your `.env` (see **Settings** for instructions). "
                "Meanwhile, your notes, quizzes, flashcards, and analytics all work offline.")

    system = chat_system_prompt(context)
    # Build conversation including prior turns for follow-up support.
    history = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in messages[:-1][-8:]
    )
    prompt = (
        f"{system}\n\n--- CONVERSATION SO FAR ---\n{history}\n\n--- NEW QUESTION ---\n{user_input}"
        "\n\nAnswer clearly. If you reference notes, name the topic. Keep it focused."
    )
    try:
        with st.spinner("Thinking…"):
            answer = app.ai.generate_text(prompt, temperature=0.5, max_output_tokens=1500)
    except Exception as exc:  # noqa: BLE001 - graceful
        return (f"⚠️ I couldn't reach the AI service just now.\n\n`{exc}`\n\n"
                "Please check your API key / network and try again. Your notes are safe.")

    refs = ""
    if references:
        refs = "\n\n---\n📎 *Relevant topics in your notes:* " + ", ".join(references[:6])
    return answer.strip() + refs


def _build_context(app, ctx_choice: str, notes: list) -> tuple[str, list[str]]:
    """Build truncated context string + reference topic list."""
    if ctx_choice == "📄 No context (general tutor)":
        return "", []
    selected = None
    if ctx_choice.startswith("📝 "):
        title = ctx_choice[2:].strip()
        selected = [n for n in notes if n.title == title]
    chosen = selected if selected is not None else notes

    chunks: list[str] = []
    references: list[str] = []
    budget = MAX_NOTE_CHARS_FOR_AI
    for n in chosen:
        if n.topic and n.topic not in references:
            references.append(n.topic)
        header = f"# {n.title}\n"
        body = n.content
        piece = header + body
        if len(piece) > budget:
            piece = header + truncate(body, max(0, budget - len(header)))
        chunks.append(piece)
        budget -= len(piece)
        if budget <= 0:
            break
    return "\n\n".join(chunks), references


def _load_history(app, session_id: str) -> list[dict]:
    rows = app.db.query(
        "SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id", (session_id,)
    )
    return [{"role": r["role"], "content": r["content"]} for r in rows]
