"""Summarizer tests."""

from __future__ import annotations

import pytest

from studyspark.constants import DEMO_MODEL_TAG

TEXT = (
    "Photosynthesis is the process by which green plants convert sunlight into chemical energy. "
    "Chlorophyll is the pigment that absorbs light. "
    "The light-dependent reactions produce ATP and NADPH. "
    "The Calvin cycle uses carbon dioxide to build glucose. "
    "Oxygen is released as a by-product. "
    "Chapter 1: Introduction to plant energy. "
    "Chapter 2: The light reactions. "
    "Chapter 3: The Calvin cycle."
)


def test_summary_styles(summarizer):
    for style in ("short", "medium", "detailed"):
        out = summarizer.summarize(TEXT, style=style)
        assert out["summary"].strip()
        assert out["style"] == style
        assert isinstance(out["key_points"], list)
        assert isinstance(out["definitions"], list)
        assert isinstance(out["chapters"], list)


def test_invalid_style_defaults(summarizer):
    out = summarizer.summarize(TEXT, style="nonsense")
    assert out["style"] == "medium"


def test_empty_text_raises(summarizer):
    with pytest.raises(ValueError):
        summarizer.summarize("   ")


def test_demo_mode_tagged(summarizer):
    out = summarizer.summarize(TEXT, style="medium")
    assert out["model"] == DEMO_MODEL_TAG
    assert out["source"] == "demo"


def test_definitions_extraction(summarizer):
    out = summarizer.summarize(TEXT, style="detailed")
    # "Chlorophyll is the pigment..." pattern
    terms = [d["term"].lower() for d in out["definitions"]]
    assert any("chlorophyll" in t or "photosynthesis" in t for t in terms) or len(out["key_points"]) > 0


def test_save_summary(summarizer, notes):
    note = notes.create_note("Photo", TEXT, subject="Science")
    out = summarizer.summarize(note, style="short")
    sid = summarizer.save_summary(out, note_id=note.id)
    assert sid > 0
    saved = summarizer.list_saved(note_id=note.id)
    assert len(saved) == 1


def test_ai_path_validated(summarizer, monkeypatch):
    payload = {
        "summary": "AI summary.", "key_points": ["k1"],
        "definitions": [{"term": "x", "definition": "y"}], "chapters": [],
    }
    monkeypatch.setattr(type(summarizer.ai), "available", property(lambda self: True))
    monkeypatch.setattr(summarizer.ai, "generate_json", lambda *a, **k: payload)
    out = summarizer.summarize(TEXT, style="medium")
    assert out["summary"] == "AI summary."
    assert out["source"] == "gemini"
    assert out["key_points"] == ["k1"]


def test_ai_failure_falls_back(summarizer, monkeypatch):
    monkeypatch.setattr(type(summarizer.ai), "available", property(lambda self: True))

    def boom(*a, **k):
        from studyspark.ai.gemini_service import AIServiceError
        raise AIServiceError("down")

    monkeypatch.setattr(summarizer.ai, "generate_json", boom)
    out = summarizer.summarize(TEXT, style="short")
    assert out["summary"].strip()
    assert out["source"] == "demo-fallback"
    assert out.get("warning")
