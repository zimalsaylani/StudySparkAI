"""Settings page — Gemini config guidance, study preferences, app info, security."""

from __future__ import annotations

import streamlit as st

from studyspark.constants import APP_NAME, APP_TAGLINE, APP_VERSION, DIFFICULTY_LEVELS, SUMMARY_STYLES
from studyspark.ui.components import info_card, page_header, section

SETUP_GUIDE = """
**1. Get a Gemini API key (free tier available)**
- Go to **https://aistudio.google.com/app/apikey**
- Sign in with a Google account and click **Create API key**.
- Copy the key. **Keep it secret — do not share it or commit it.**

**2. Add it to `.env` (never to the UI)**
```bash
cp .env.example .env
```
Edit `.env`:
```ini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-1.5-flash
```
Restart `streamlit run app.py`. StudySpark reads the key from the environment
with `python-dotenv`. Keys are **never** stored in the database, shown in the
UI, written to logs, or committed to git (`.env` is gitignored).

**3. Optional: Streamlit secrets**
You can instead put `GEMINI_API_KEY` in `.streamlit/secrets.toml`
(see `.streamlit/secrets.toml.example`). Never commit that file.

**No key?** StudySpark runs in **limited demo mode**: every non-AI feature
works, and AI features fall back to clearly-labelled offline heuristics.
"""


def render(app) -> None:
    page_header("Settings", "Gemini API configuration, study preferences, security & app info.", icon="⚙️")

    tab_api, tab_prefs, tab_about = st.tabs(["🔑 Gemini API", "🎓 Preferences", "ℹ️ About"])

    # ---------------- Gemini API ----------------
    with tab_api:
        section("Gemini API status", "🔌")
        c1, c2, c3 = st.columns(3)
        c1.metric("API key", "Configured" if app.ai.available else "Not set")
        c2.metric("Model", app.ai.model)
        c3.metric("Demo mode", "On" if app.settings.demo_mode else "Off")

        if app.ai.available:
            st.success("A Gemini API key is configured. AI features are enabled.", icon="✅")
        else:
            st.warning("No Gemini API key detected. AI features use offline demo mode.", icon="🟡")

        # Security: never render the key itself.
        st.markdown(
            "<span class='ss-badge green'>🔒 Keys are read from environment / .env only — never shown or stored here.</span>",
            unsafe_allow_html=True,
        )

        if st.button("🧪 Test connection", type="primary"):
            if not app.ai.available:
                st.error("No API key configured. Add GEMINI_API_KEY to your .env first.")
            else:
                with st.spinner("Pinging Gemini…"):
                    ok = app.ai.ping()
                if ok:
                    st.success("✅ Connection successful! Gemini responded.")
                else:
                    st.error("❌ Could not reach Gemini. Check your key, model, and network.")

        st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)
        section("Setup guide", "📘")
        st.markdown(SETUP_GUIDE)

        st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)
        section("Secure configuration management", "🛡️")
        info_card(
            "What we protect",
            "<ul>"
            "<li>API key lives in <code>.env</code> / environment / Streamlit secrets — never the database.</li>"
            "<li><code>.env</code> and <code>secrets.toml</code> are gitignored.</li>"
            "<li>The UI shows only <i>Configured / Not set</i>, never the key or any fragment.</li>"
            "<li>No secrets are written to logs.</li>"
            "<li>All SQL is parameterized; uploaded files are sanitized.</li>"
            "</ul>",
            icon="🔒",
        )

    # ---------------- Preferences ----------------
    with tab_prefs:
        section("Study preferences", "🎓")
        current_name = _get(app, "user_name", app.settings.user_name)
        current_goal = _get(app, "daily_goal_minutes", "30")
        current_diff = _get(app, "preferred_difficulty", "Medium")
        current_style = _get(app, "default_summary_style", "medium")

        with st.form("prefs_form"):
            user_name = st.text_input("Your name", value=current_name, placeholder="e.g. Alex")
            daily_goal = st.number_input("Daily study goal (minutes)", min_value=5, max_value=600,
                                         value=int(float(current_goal or 30)), step=5)
            difficulty = st.selectbox("Preferred quiz difficulty", DIFFICULTY_LEVELS,
                                      index=DIFFICULTY_LEVELS.index(current_diff) if current_diff in DIFFICULTY_LEVELS else 1)
            style = st.selectbox("Default summary style", SUMMARY_STYLES,
                                 index=SUMMARY_STYLES.index(current_style) if current_style in SUMMARY_STYLES else 1)
            if st.form_submit_button("Save preferences", type="primary"):
                _set(app, "user_name", user_name.strip())
                _set(app, "daily_goal_minutes", str(int(daily_goal)))
                _set(app, "preferred_difficulty", difficulty)
                _set(app, "default_summary_style", style)
                st.success("Preferences saved.")
                st.rerun()

        st.markdown("<hr class='ss-divider'/>", unsafe_allow_html=True)
        section("Data", "💾")
        info_card(
            "Local persistence",
            f"Your notes, quizzes, flashcards, sessions & progress are stored in a local SQLite database at "
            f"<code>{app.settings.db_path}</code>. Everything survives restarts. Delete the file to reset.",
            icon="🗄️",
        )

    # ---------------- About ----------------
    with tab_about:
        section("Application information", "ℹ️")
        info_card(
            APP_NAME,
            f"<b>{APP_TAGLINE}</b><br/>Version {APP_VERSION}<br/><br/>"
            "A premium AI-powered EdTech study companion built with "
            "<b>Streamlit</b>, <b>SQLite</b>, <b>Google Gemini</b>, <b>Plotly</b>, and <b>PyMuPDF</b>. "
            "Modular OOP architecture · pytest suite · secure configuration.",
            icon="📚",
        )
        st.markdown("<div style='height:.6rem'></div>", unsafe_allow_html=True)
        a, b = st.columns(2)
        with a:
            info_card("Tech stack",
                      "Python 3.11+ · Streamlit · SQLite · Google Gemini API · Plotly · PyMuPDF · python-dotenv",
                      icon="🧩")
        with b:
            info_card("Privacy",
                      "Local-first. Your study data stays on your machine. Only the text you choose to send "
                      "is transmitted to Gemini when AI features are used with your own key.",
                      icon="🛡️")
        st.markdown(
            f"<div style='color:var(--ss-muted);font-size:.8rem;margin-top:1rem'>"
            f"{APP_NAME} v{APP_VERSION} · built for hackathon demo</div>",
            unsafe_allow_html=True,
        )


def _get(app, key: str, default: str = "") -> str:
    row = app.db.query_one("SELECT value FROM app_settings WHERE key = ?", (key,))
    return row["value"] if row and row["value"] is not None else default


def _set(app, key: str, value: str) -> None:
    app.db.execute("INSERT INTO app_settings (key, value) VALUES (?, ?) "
                   "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
