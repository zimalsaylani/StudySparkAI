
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
    color-scheme: light;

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

html, body, .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: var(--ss-ink);
}

h1, h2, h3, h4, .ss-title {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
    letter-spacing: -0.02em;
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

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #F5F3FF 0%, #EDE7F6 100%);
    border-right: 1px solid var(--ss-border);
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.4rem;
}

.ss-logo {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 4px 22px;
}

.ss-logo-mark {
    width: 46px;
    height: 46px;
    border-radius: 14px;
    background: var(--ss-gradient);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 23px;
    box-shadow: 0 5px 15px rgba(109,40,217,.20);
}

.ss-logo-text {
    color: var(--ss-ink);
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.12rem;
    font-weight: 800;
    line-height: 1.3;
}

.ss-logo-sub {
    color: var(--ss-muted);
    font-size: .72rem;
    margin-top: 3px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > label {
    color: var(--ss-muted);
    font-size: .72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: .08em;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > div {
    gap: 5px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    border-radius: 12px;
    padding: 9px 12px;
    color: var(--ss-ink);
    transition: background .2s ease, color .2s ease;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: rgba(139,92,246,.12);
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: #FFFFFF;
    color: var(--ss-primary);
    font-weight: 700;
    box-shadow: 0 3px 12px rgba(109,40,217,.08);
}

.ss-divider {
    border: none;
    border-top: 1px solid rgba(109,40,217,.12);
    margin: 18px 0;
}

.ss-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 7px 11px;
    border-radius: 20px;
    font-size: .73rem;
    font-weight: 600;
}

.ss-badge.green {
    color: #047857;
    background: #D1FAE5;
}

.ss-badge.amber {
    color: #92400E;
    background: #FEF3C7;
}

.ss-badge.red {
    color: #B91C1C;
    background: #FEE2E2;
}

/* Page headings */
.ss-page-title {
    color: var(--ss-ink);
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -.04em;
    margin-bottom: 4px;
}

.ss-page-sub {
    color: var(--ss-muted);
    font-size: .95rem;
    margin-bottom: 24px;
}

/* Gradient banner */
.ss-banner {
    background: var(--ss-gradient);
    border-radius: 20px;
    padding: 28px 30px;
    color: white;
    box-shadow: 0 10px 30px rgba(109,40,217,.18);
}

.ss-banner h1,
.ss-banner h2,
.ss-banner h3,
.ss-banner p {
    color: white;
}

/* Cards */
.ss-card {
    background: var(--ss-surface);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius);
    padding: 22px;
    box-shadow: var(--ss-shadow);
    transition: transform .2s ease, box-shadow .2s ease;
}

.ss-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--ss-shadow-hover);
}

.ss-metric {
    background: linear-gradient(145deg, #FFFFFF 0%, #F5F3FF 100%);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius);
    padding: 20px;
    box-shadow: var(--ss-shadow);
}

.ss-metric-label {
    color: var(--ss-muted);
    font-size: .82rem;
    font-weight: 600;
}

.ss-metric-value {
    color: var(--ss-ink);
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.9rem;
    font-weight: 800;
}

/* Sections */
.ss-section {
    color: var(--ss-ink);
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.15rem;
    font-weight: 700;
    margin: 24px 0 14px;
}

/* Buttons */
.stButton > button {
    border-radius: 12px;
    border: 1px solid transparent;
    background: var(--ss-gradient);
    color: #FFFFFF;
    font-weight: 700;
    padding: 9px 18px;
    transition: transform .2s ease, box-shadow .2s ease;
}

.stButton > button:hover {
    color: #FFFFFF;
    border-color: transparent;
    box-shadow: 0 6px 18px rgba(109,40,217,.22);
    transform: translateY(-1px);
}

.stButton > button:focus {
    box-shadow: 0 0 0 3px rgba(139,92,246,.20);
}

/* Inputs */
.stTextInput input,
.stTextArea textarea,
.stSelectbox > div > div,
.stNumberInput input,
.stMultiSelect > div > div {
    border-radius: 12px !important;
    border-color: var(--ss-border) !important;
}

.stTextInput input:focus,
.stTextArea textarea:focus {
    border-color: var(--ss-primary-light) !important;
    box-shadow: 0 0 0 3px rgba(139,92,246,.15) !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1px solid var(--ss-border);
}

.stTabs [data-baseweb="tab"] {
    border-radius: 10px 10px 0 0;
    color: var(--ss-muted);
    font-weight: 600;
}

.stTabs [aria-selected="true"] {
    color: var(--ss-primary) !important;
    border-bottom-color: var(--ss-primary) !important;
}

/* Expanders */
.streamlit-expanderHeader {
    color: var(--ss-ink);
    font-weight: 600;
    border-radius: 12px;
}

[data-testid="stExpander"] {
    border: 1px solid var(--ss-border);
    border-radius: 14px;
    background: #FFFFFF;
}

/* Feature tiles */
.ss-tile {
    background: linear-gradient(145deg, #FFFFFF 0%, #F5F3FF 100%);
    border: 1px solid var(--ss-border);
    border-radius: 16px;
    padding: 20px;
    height: 100%;
    transition: all .2s ease;
}

.ss-tile:hover {
    border-color: var(--ss-primary-light);
    box-shadow: var(--ss-shadow-hover);
    transform: translateY(-2px);
}

/* Activity */
.ss-activity {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 14px;
    background: #FFFFFF;
    border: 1px solid var(--ss-border);
    border-radius: 12px;
    margin-bottom: 9px;
}

/* Definition card */
.ss-def {
    background: linear-gradient(135deg, #F5F3FF 0%, #EFF6FF 100%);
    border-left: 4px solid var(--ss-primary-light);
    border-radius: 12px;
    padding: 16px 18px;
    margin: 12px 0;
}

.ss-kp {
    display: inline-block;
    background: #EDE7F6;
    color: var(--ss-primary-dark);
    border-radius: 8px;
    padding: 3px 8px;
    font-weight: 600;
}

/* Progress */
.ss-progress {
    height: 9px;
    background: #EDE7F6;
    border-radius: 20px;
    overflow: hidden;
}

.ss-progress > div {
    height: 100%;
    background: var(--ss-gradient);
    border-radius: 20px;
}

/* Flashcard */
.ss-flashcard {
    perspective: 1000px;
    width: 100%;
    min-height: 220px;
}

.ss-flashcard-inner {
    position: relative;
    width: 100%;
    min-height: 220px;
    transition: transform .6s;
    transform-style: preserve-3d;
}

.ss-flashcard-front,
.ss-flashcard-back {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 24px;
    border-radius: 18px;
    background: linear-gradient(135deg, #F5F3FF 0%, #EFF6FF 100%);
    border: 1px solid var(--ss-border);
    backface-visibility: hidden;
    color: var(--ss-ink);
}

.ss-flashcard-back {
    transform: rotateY(180deg);
}

.ss-flashcard.flipped .ss-flashcard-inner {
    transform: rotateY(180deg);
}

/* Empty state */
.ss-empty {
    text-align: center;
    padding: 44px 24px;
    background: linear-gradient(145deg, #FFFFFF 0%, #F5F3FF 100%);
    border: 1px dashed #D8CCF3;
    border-radius: 18px;
}

.ss-empty-icon {
    font-size: 2.5rem;
    margin-bottom: 12px;
}

/* Chat */
[data-testid="stChatMessage"] {
    background: #FFFFFF;
    border: 1px solid var(--ss-border);
    border-radius: 16px;
    padding: 14px;
}

/* Scrollbar */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: #F5F3FF;
}

::-webkit-scrollbar-thumb {
    background: #C4B5FD;
    border-radius: 10px;
}

::-webkit-scrollbar-thumb:hover {
    background: #8B5CF6;
}
</style>
"""


def inject_theme() -> None:
    """Inject the StudySpark AI design system."""
    st.markdown(CSS, unsafe_allow_html=True)
