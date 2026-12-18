
"""Premium design system: palette + injected CSS."""

from __future__ import annotations

import streamlit as st

PALETTE = {
    "primary": "#6D28D9",
    "primary_dark": "#5B21B6",
    "primary_light": "#8B5CF6",
    "lavender": "#EDE7F6",
    "lavender_soft": "#F5F3FF",
    "blue": "#60A5FA",
    "blue_dark": "#2563EB",
    "off_white": "#FAFAFC",
    "surface": "#FFFFFF",
    "ink": "#1E1B2E",
    "muted": "#6B7280",
    "border": "#ECE9F5",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "gradient": "linear-gradient(135deg, #6D28D9 0%, #8B5CF6 45%, #60A5FA 100%)",
}

CSS = """
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

:root {
    --ss-primary: #6D28D9;
    --ss-primary-dark: #5B21B6;
    --ss-primary-light: #8B5CF6;
    --ss-lavender: #EDE7F6;
    --ss-lavender-soft: #F5F3FF;
    --ss-blue: #60A5FA;
    --ss-blue-dark: #2563EB;
    --ss-off-white: #FAFAFC;
    --ss-surface: #FFFFFF;
    --ss-ink: #1E1B2E;
    --ss-muted: #6B7280;
    --ss-border: #ECE9F5;
    --ss-gradient: linear-gradient(135deg, #6D28D9 0%, #8B5CF6 45%, #60A5FA 100%);
    --ss-shadow: 0 1px 3px rgba(30,27,46,.06), 0 8px 24px rgba(109,40,217,.06);
    --ss-shadow-hover: 0 4px 12px rgba(30,27,46,.10), 0 16px 40px rgba(109,40,217,.14);
    --ss-radius: 16px;
}

/* ---------- Global ---------- */

/* Keep global styling away from Streamlit's internal class names. */
html, body, .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: var(--ss-ink);
}

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background: var(--ss-off-white) !important;
    color: var(--ss-ink) !important;
}

.stApp p,
.stApp li,
.stApp label,
.stApp span,
.stApp div {
    color: inherit;
}

h1, h2, h3, h4, h5, h6, .ss-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    letter-spacing: -0.02em;
    color: var(--ss-ink);
}

.stMarkdown,
.stMarkdown p,
.stMarkdown li,
.stMarkdown span {
    color: var(--ss-ink);
}

.stCaption,
[data-testid="stCaptionContainer"] {
    color: var(--ss-muted) !important;
}

.stApp {
    background: var(--ss-off-white);
}

/* Hide default Streamlit chrome */

#MainMenu { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; height: 0; }
footer { visibility: hidden; }
.stDeployButton { display: none; }
[data-testid="stToolbar"] { display: none; }

.block-container {
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* ---------- Sidebar ---------- */

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #F5F3FF 0%, #EDE7F6 100%) !important;
    border-right: 1px solid #ECE9F5;
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.4rem;
}

/* Sidebar branding */

.ss-logo {
    display: flex;
    align-items: center;
    gap: .7rem;
    padding: .4rem .2rem 1rem .2rem;
}

.ss-logo .ss-logo-mark {
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: var(--ss-gradient);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    box-shadow: var(--ss-shadow);
}

.ss-logo .ss-logo-text {
    font-weight: 800;
    font-size: 1.15rem;
    line-height: 1.1;
    color: #1E1B2E !important;
}

.ss-logo .ss-logo-sub {
    font-size: .72rem;
    color: #6B7280 !important;
    font-weight: 500;
}

/* Sidebar navigation */

[data-testid="stSidebar"] [data-testid="stRadio"] > label {
    display: none !important;
}

[data-testid="stSidebar"] [role="radiogroup"] {
    display: flex;
    flex-direction: column;
    gap: .25rem;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 12px !important;
    padding: .55rem .8rem !important;
    width: 100%;
    transition: all .18s ease;
    color: #1E1B2E !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label p,
[data-testid="stSidebar"] [role="radiogroup"] label span {
    color: #1E1B2E !important;
    font-weight: 500;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(109,40,217,.08) !important;
    border-color: rgba(109,40,217,.18) !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: #FFFFFF !important;
    border-color: rgba(109,40,217,.25) !important;
    box-shadow: var(--ss-shadow);
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p,
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) span {
    color: #6D28D9 !important;
    font-weight: 600 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] input[type="radio"] {
    accent-color: #6D28D9 !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label [data-baseweb="radio"] > div:first-child {
    border-color: #B9B2CC !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) [data-baseweb="radio"] > div:first-child {
    border-color: #6D28D9 !important;
}

.ss-divider {
    height: 1px;
    background: #D8D1E6;
    border: none;
    margin: 1.2rem 0;
}

/* ---------- Cards ---------- */

.ss-card {
    background: var(--ss-surface);
    color: var(--ss-ink);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius);
    padding: 1.25rem 1.4rem;
    box-shadow: var(--ss-shadow);
    transition: transform .18s ease, box-shadow .18s ease;
    height: 100%;
}

.ss-card:hover {
    box-shadow: var(--ss-shadow-hover);
}

.ss-metric {
    background: var(--ss-surface);
    color: var(--ss-ink);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius);
    padding: 1.1rem 1.25rem;
    box-shadow: var(--ss-shadow);
    transition: transform .18s ease, box-shadow .18s ease;
    position: relative;
    overflow: hidden;
}

.ss-metric:hover {
    transform: translateY(-3px);
    box-shadow: var(--ss-shadow-hover);
}

.ss-metric .ss-metric-icon {
    width: 40px;
    height: 40px;
    border-radius: 11px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    margin-bottom: .55rem;
    background: var(--ss-lavender);
}

.ss-metric .ss-metric-value {
    font-size: 1.7rem;
    font-weight: 800;
    line-height: 1.1;
    color: var(--ss-ink);
}

.ss-metric .ss-metric-label {
    font-size: .8rem;
    color: var(--ss-muted);
    font-weight: 600;
    margin-top: .2rem;
    text-transform: uppercase;
    letter-spacing: .03em;
}

.ss-metric .ss-metric-delta {
    font-size: .78rem;
    margin-top: .35rem;
    color: var(--ss-muted);
}

/* ---------- Banner ---------- */

.ss-banner {
    background: var(--ss-gradient);
    color: #fff !important;
    border-radius: var(--ss-radius);
    padding: 1.8rem 2rem;
    box-shadow: var(--ss-shadow-hover);
    margin-bottom: 1.4rem;
    position: relative;
    overflow: hidden;
}

.ss-banner h1,
.ss-banner h2,
.ss-banner p,
.ss-banner span {
    color: #fff !important;
    margin: 0;
}

.ss-banner .ss-banner-sub {
    opacity: .92;
    margin-top: .45rem;
    font-size: 1rem;
}

.ss-page-title {
    font-size: 1.6rem;
    font-weight: 800;
    margin: 0 0 .2rem 0;
    color: var(--ss-ink) !important;
}

.ss-page-sub {
    color: var(--ss-muted) !important;
    margin: 0 0 1.2rem 0;
    font-size: .98rem;
}

/* ---------- Sections ---------- */

.ss-section-title {
    font-size: 1.15rem;
    font-weight: 700;
    margin: 1.4rem 0 .8rem 0;
    display: flex;
    align-items: center;
    gap: .5rem;
    color: var(--ss-ink) !important;
}

.ss-divider {
    height: 1px;
    background: var(--ss-border);
    border: none;
    margin: 1.2rem 0;
}

/* ---------- Badges ---------- */

.ss-badge {
    display: inline-block;
    padding: .22rem .65rem;
    border-radius: 999px;
    font-size: .74rem;
    font-weight: 600;
    background: var(--ss-lavender);
    color: var(--ss-primary) !important;
    border: 1px solid rgba(109,40,217,.15);
}

.ss-badge.blue {
    background: #E0EFFF;
    color: var(--ss-blue-dark) !important;
    border-color: rgba(37,99,235,.18);
}

.ss-badge.green {
    background: #D1FAE5;
    color: #047857 !important;
    border-color: rgba(16,185,129,.2);
}

.ss-badge.amber {
    background: #FEF3C7;
    color: #B45309 !important;
    border-color: rgba(245,158,11,.2);
}

.ss-badge.red {
    background: #FEE2E2;
    color: #B91C1C !important;
    border-color: rgba(239,68,68,.2);
}

/* ---------- Buttons ---------- */

.stButton > button,
.stDownloadButton > button,
.stFormSubmitButton > button {
    border-radius: 12px;
    font-weight: 600;
    border: 1px solid var(--ss-border);
    transition: all .18s ease;
    padding: .5rem 1.1rem;
    color: var(--ss-ink);
    background: #FFFFFF;
}

.stButton > button:hover,
.stDownloadButton > button:hover,
.stFormSubmitButton > button:hover {
    transform: translateY(-1px);
}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: var(--ss-gradient);
    color: #fff !important;
    border: none;
    box-shadow: 0 4px 14px rgba(109,40,217,.30);
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {
    box-shadow: 0 8px 22px rgba(109,40,217,.40);
    filter: brightness(1.03);
}

/* ---------- Inputs ---------- */

.stTextInput input,
.stTextArea textarea,
.stSelectbox > div > div,
.stNumberInput input,
.stMultiSelect > div > div {
    border-radius: 12px !important;
    border-color: var(--ss-border) !important;
    background-color: #FFFFFF !important;
    color: var(--ss-ink) !important;
    -webkit-text-fill-color: var(--ss-ink) !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder {
    color: var(--ss-muted) !important;
    -webkit-text-fill-color: var(--ss-muted) !important;
    opacity: 1;
}

.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: var(--ss-primary-light) !important;
    box-shadow: 0 0 0 3px rgba(139,92,246,.15) !important;
}

/* Selectbox and dropdown text */
[data-baseweb="select"] *,
[data-baseweb="popover"] *,
[data-baseweb="menu"] * {
    color: var(--ss-ink) !important;
}

[data-baseweb="popover"],
[data-baseweb="menu"] {
    background: #FFFFFF !important;
}

/* ---------- Tabs / Expander ---------- */

.stTabs [data-baseweb="tab-list"] {
    gap: .4rem;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 10px 10px 0 0;
    font-weight: 600;
    color: var(--ss-muted) !important;
}

.stTabs [data-baseweb="tab"][aria-selected="true"] {
    color: var(--ss-primary) !important;
}

[data-testid="stExpander"] {
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius);
    box-shadow: var(--ss-shadow);
    background: var(--ss-surface);
    color: var(--ss-ink);
}

/* ---------- Feature tiles ---------- */

.ss-tile {
    background: var(--ss-surface);
    color: var(--ss-ink);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius);
    padding: 1.3rem;
    box-shadow: var(--ss-shadow);
    transition: transform .18s ease, box-shadow .18s ease;
    height: 100%;
    cursor: default;
}

.ss-tile:hover {
    transform: translateY(-4px);
    box-shadow: var(--ss-shadow-hover);
}

.ss-tile .ss-tile-icon {
    width: 46px;
    height: 46px;
    border-radius: 12px;
    background: var(--ss-gradient);
    color: #fff !important;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    margin-bottom: .8rem;
}

.ss-tile .ss-tile-title {
    font-weight: 700;
    font-size: 1.02rem;
    margin-bottom: .3rem;
    color: var(--ss-ink) !important;
}

.ss-tile .ss-tile-desc {
    color: var(--ss-muted) !important;
    font-size: .88rem;
}

/* ---------- Activity ---------- */

.ss-activity {
    display: flex;
    align-items: center;
    gap: .8rem;
    padding: .7rem .2rem;
    border-bottom: 1px solid var(--ss-border);
}

.ss-activity:last-child {
    border-bottom: none;
}

.ss-activity .ss-activity-icon {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: var(--ss-lavender);
    display: flex;
    align-items: center;
    justify-content: center;
}

.ss-activity .ss-activity-title {
    font-weight: 600;
    font-size: .92rem;
    color: var(--ss-ink) !important;
}

.ss-activity .ss-activity-meta {
    color: var(--ss-muted) !important;
    font-size: .78rem;
}

/* ---------- Definition card ---------- */

.ss-def {
    background: var(--ss-lavender-soft);
    border: 1px solid var(--ss-border);
    border-left: 4px solid var(--ss-primary-light);
    border-radius: 12px;
    padding: .9rem 1.1rem;
    margin-bottom: .7rem;
    color: var(--ss-ink);
}

.ss-def .ss-def-term {
    font-weight: 700;
    color: var(--ss-primary) !important;
}

.ss-kp {
    display: flex;
    gap: .6rem;
    align-items: flex-start;
    padding: .45rem 0;
    color: var(--ss-ink);
}

.ss-kp .ss-kp-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--ss-gradient);
    margin-top: .5rem;
    flex-shrink: 0;
}

/* ---------- Progress ---------- */

.ss-progress {
    background: var(--ss-lavender);
    border-radius: 999px;
    height: 10px;
    overflow: hidden;
    width: 100%;
}

.ss-progress > div {
    background: var(--ss-gradient);
    height: 100%;
    border-radius: 999px;
    transition: width .4s ease;
}

/* ---------- Flashcards ---------- */

.ss-flashcard {
    perspective: 1000px;
    width: 100%;
    height: 230px;
    margin-bottom: 1rem;
}

.ss-flashcard-inner {
    position: relative;
    width: 100%;
    height: 100%;
    transition: transform .5s;
    transform-style: preserve-3d;
    cursor: pointer;
}

.ss-flashcard.flipped .ss-flashcard-inner {
    transform: rotateY(180deg);
}

.ss-flashcard-face {
    position: absolute;
    inset: 0;
    backface-visibility: hidden;
    border-radius: var(--ss-radius);
    display: flex;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 1.4rem;
    border: 1px solid var(--ss-border);
    box-shadow: var(--ss-shadow);
    background: var(--ss-surface);
    color: var(--ss-ink);
}

.ss-flashcard-back {
    transform: rotateY(180deg);
    background: var(--ss-lavender-soft);
}

.ss-flashcard-front {
    background: var(--ss-surface);
}

/* ---------- Empty state ---------- */

.ss-empty {
    text-align: center;
    padding: 3rem 1rem;
    color: var(--ss-muted) !important;
}

.ss-empty .ss-empty-icon {
    font-size: 2.6rem;
    margin-bottom: .6rem;
}

/* ---------- Scrollbar ---------- */

::-webkit-scrollbar {
    width: 10px;
    height: 10px;
}

::-webkit-scrollbar-thumb {
    background: #D6CFE8;
    border-radius: 8px;
}

::-webkit-scrollbar-track {
    background: transparent;
}

/* ---------- Chat ---------- */

[data-testid="stChatMessage"] {
    background: var(--ss-surface);
    border: 1px solid var(--ss-border);
    border-radius: 14px;
    box-shadow: var(--ss-shadow);
    color: var(--ss-ink);
}

[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] span {
    color: var(--ss-ink);
}

</style>
"""


def inject_theme() -> None:
    """Inject the global stylesheet once per run."""
    st.markdown(CSS, unsafe_allow_html=True)
