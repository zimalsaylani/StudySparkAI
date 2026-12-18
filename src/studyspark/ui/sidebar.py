
"""Sidebar navigation + branding."""

from __future__ import annotations

import streamlit as st

from studyspark.constants import APP_NAME, APP_TAGLINE, APP_VERSION, NAVIGATION


def render_sidebar(current: str, *, ai_available: bool, demo_mode: bool) -> str:
    """Render branded sidebar + nav; return selected page name."""

    with st.sidebar:

        # Application branding
        st.markdown(
            f"""
            <div class="ss-logo">
                <div class="ss-logo-mark">📚</div>
                <div>
                    <div class="ss-logo-text">{APP_NAME}</div>
                    <div class="ss-logo-sub">{APP_TAGLINE}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Navigation options
        labels = [f"{icon}  {name}" for name, icon in NAVIGATION]
        names = [name for name, _ in NAVIGATION]

        default_index = names.index(current) if current in names else 0

        choice = st.radio(
            "Navigate",
            labels,
            index=default_index,
            key="ss_nav_radio",
            label_visibility="collapsed",
        )

        selected = names[labels.index(choice)]

        # Divider
        st.markdown(
            "<hr class='ss-divider'/>",
            unsafe_allow_html=True,
        )

        # AI connection status
        if ai_available:
            status = "🟢 Gemini connected"
            kind = "green"

        elif demo_mode:
            status = "🟡 Demo mode (offline)"
            kind = "amber"

        else:
            status = "🔴 No API key"
            kind = "red"

        st.markdown(
            f'<span class="ss-badge {kind}">{status}</span>',
            unsafe_allow_html=True,
        )

        # Footer
        st.markdown(
            f"""
            <div style="
                color: #6B7280;
                font-size: 0.75rem;
                margin-top: 1rem;
            ">
                StudySpark AI · v{APP_VERSION}
            </div>
            """,
            unsafe_allow_html=True,
        )

    return selected
