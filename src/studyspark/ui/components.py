"""Reusable UI components rendered as styled HTML."""

from __future__ import annotations

import html
from typing import Iterable

import streamlit as st


def _e(text: object) -> str:
    return html.escape(str(text))


def page_header(title: str, subtitle: str = "", icon: str = "") -> None:
    """Consistent page header."""
    icon_html = f"<span style='margin-right:.5rem'>{_e(icon)}</span>" if icon else ""
    st.markdown(
        f"""
        <div class="ss-page-header">
            <h1 class="ss-page-title">{icon_html}{_e(title)}</h1>
            <p class="ss-page-sub">{_e(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def gradient_banner(title: str, subtitle: str = "", icon: str = "✨") -> None:
    st.markdown(
        f"""
        <div class="ss-banner">
            <h2>{_e(icon)}&nbsp; {_e(title)}</h2>
            <p class="ss-banner-sub">{_e(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: object, icon: str = "📊", delta: str = "") -> None:
    delta_html = f'<div class="ss-metric-delta">{_e(delta)}</div>' if delta else ""
    st.markdown(
        f"""
        <div class="ss-metric">
            <div class="ss-metric-icon">{_e(icon)}</div>
            <div class="ss-metric-value">{_e(value)}</div>
            <div class="ss-metric-label">{_e(label)}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section(title: str, icon: str = "") -> None:
    icon_html = f"{_e(icon)} " if icon else ""
    st.markdown(f'<div class="ss-section-title">{icon_html}{_e(title)}</div>', unsafe_allow_html=True)


def feature_tile(title: str, description: str, icon: str = "✨") -> None:
    st.markdown(
        f"""
        <div class="ss-tile">
            <div class="ss-tile-icon">{_e(icon)}</div>
            <div class="ss-tile-title">{_e(title)}</div>
            <div class="ss-tile-desc">{_e(description)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge(text: str, kind: str = "") -> str:
    cls = f"ss-badge {kind}".strip()
    return f'<span class="{cls}">{_e(text)}</span>'


def render_badge(text: str, kind: str = "") -> None:
    st.markdown(badge(text, kind), unsafe_allow_html=True)


def empty_state(message: str, icon: str = "📭", hint: str = "") -> None:
    hint_html = f"<p style='margin-top:.4rem'>{_e(hint)}</p>" if hint else ""
    st.markdown(
        f"""
        <div class="ss-empty">
            <div class="ss-empty-icon">{_e(icon)}</div>
            <p>{_e(message)}</p>{hint_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def info_card(title: str, body: str, icon: str = "ℹ️") -> None:
    st.markdown(
        f"""
        <div class="ss-card">
            <div class="ss-section-title" style="margin-top:0">{_e(icon)} {_e(title)}</div>
            <div style="color:var(--ss-muted); font-size:.92rem">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def activity_item(icon: str, title: str, meta: str = "") -> None:
    meta_html = f'<div class="ss-activity-meta">{_e(meta)}</div>' if meta else ""
    st.markdown(
        f"""
        <div class="ss-activity">
            <div class="ss-activity-icon">{_e(icon)}</div>
            <div><div class="ss-activity-title">{_e(title)}</div>{meta_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def definition_card(term: str, definition: str) -> None:
    st.markdown(
        f"""
        <div class="ss-def">
            <span class="ss-def-term">{_e(term)}</span> — {_e(definition)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def key_points(points: Iterable[str]) -> None:
    items = "".join(
        f'<div class="ss-kp"><span class="ss-kp-dot"></span><span>{_e(p)}</span></div>'
        for p in points
    )
    st.markdown(items or "<p style='color:var(--ss-muted)'>No key points.</p>", unsafe_allow_html=True)


def progress_bar(percent: float, label: str = "") -> None:
    pct = max(0.0, min(100.0, float(percent)))
    label_html = f"<div style='font-size:.8rem;color:var(--ss-muted);margin-bottom:.3rem'>{_e(label)} — {pct:.0f}%</div>" if label else ""
    st.markdown(
        f'{label_html}<div class="ss-progress"><div style="width:{pct:.1f}%"></div></div>',
        unsafe_allow_html=True,
    )


def flashcard_html(front: str, back: str, flipped: bool, label_front: str = "Question", label_back: str = "Answer") -> str:
    cls = "ss-flashcard flipped" if flipped else "ss-flashcard"
    return f"""
    <div class="{cls}">
        <div class="ss-flashcard-inner">
            <div class="ss-flashcard-face ss-flashcard-front">
                <div><div class="ss-badge" style="margin-bottom:.6rem">{_e(label_front)}</div><div style="font-size:1.1rem;font-weight:600">{_e(front)}</div></div>
            </div>
            <div class="ss-flashcard-face ss-flashcard-back">
                <div><div class="ss-badge green" style="margin-bottom:.6rem">{_e(label_back)}</div><div style="font-size:1.05rem">{_e(back)}</div></div>
            </div>
        </div>
    </div>
    """
