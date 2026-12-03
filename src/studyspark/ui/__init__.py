"""Streamlit UI design system."""

from __future__ import annotations

from studyspark.ui.theme import inject_theme, PALETTE
from studyspark.ui.components import (
    page_header,
    metric_card,
    section,
    feature_tile,
    badge,
    empty_state,
    info_card,
    activity_item,
    definition_card,
    key_points,
    progress_bar,
    gradient_banner,
)
from studyspark.ui.sidebar import render_sidebar

__all__ = [
    "inject_theme",
    "PALETTE",
    "page_header",
    "metric_card",
    "section",
    "feature_tile",
    "badge",
    "empty_state",
    "info_card",
    "activity_item",
    "definition_card",
    "key_points",
    "progress_bar",
    "gradient_banner",
    "render_sidebar",
]
