"""NoteManager CRUD + ingestion tests."""

from __future__ import annotations

import pytest

from studyspark.constants import SOURCE_MANUAL, SOURCE_TXT


def test_create_and_get(notes):
    note = notes.create_note("Photosynthesis", "Plants convert light to energy.", subject="Science", topic="Biology")
    assert note.id is not None
    assert note.source_type == SOURCE_MANUAL
    assert note.word_count > 0
    fetched = notes.get_note(note.id)
    assert fetched is not None and fetched.title == "Photosynthesis"
    assert notes.subject_name(note.subject_id) == "Science"


def test_subject_auto_create(notes):
    note = notes.create_note("X", "content", subject="Quantum Mechanics")
    assert notes.subject_name(note.subject_id) == "Quantum Mechanics"


def test_update_note(notes):
    note = notes.create_note("T", "original content")
    updated = notes.update_note(note.id, title="T2", content="new content here", topic="topicX")
    assert updated.title == "T2"
    assert updated.content == "new content here"
    assert updated.topic == "topicX"
    assert updated.word_count == 3


def test_update_missing_raises(notes):
    with pytest.raises(ValueError):
        notes.update_note(9999, title="x")


def test_delete_note(notes):
    note = notes.create_note("T", "c")
    assert notes.delete_note(note.id) is True
    assert notes.get_note(note.id) is None
    assert notes.delete_note(note.id) is False


def test_validation_empty_content(notes):
    with pytest.raises(ValueError):
        notes.create_note("Title", "   ")


def test_validation_empty_title(notes):
    with pytest.raises(ValueError):
        notes.create_note("   ", "content")


def test_list_search_filter(notes):
    notes.create_note("Algebra", "solving equations", subject="Mathematics", topic="algebra")
    notes.create_note("Gravity", "force of attraction", subject="Science", topic="physics")
    assert len(notes.list_notes(search="equations")) == 1
    assert len(notes.list_notes(topic="physics")) == 1
    sci = next(s for s in notes.list_subjects() if s.name == "Science")
    assert len(notes.list_notes(subject_id=sci.id)) >= 1


def test_total_notes(notes):
    base = notes.total_notes()
    notes.create_note("A", "x")
    assert notes.total_notes() == base + 1


def test_import_txt_file(notes):
    data = b"Hello world.\n\nThis is a plain text note about testing."
    note = notes.import_file("my note.txt", data, subject="General")
    assert note.source_type == SOURCE_TXT
    assert note.source_filename == "my_note.txt"  # sanitized
    assert "plain text" in note.content
    assert note.title == "my note"


def test_import_txt_sanitizes_filename(notes):
    note = notes.import_file("../../evil.txt", b"safe content", subject="General")
    assert note.source_filename == "evil.txt"
    assert note.id is not None


def test_save_and_list_summaries(notes):
    note = notes.create_note("N", "content")
    sid = notes.save_summary(note.id, "A summary", style="short", title="N",
                             key_points=["a", "b"], definitions=[{"term": "x", "definition": "y"}], chapters=[])
    saved = notes.list_summaries(note_id=note.id)
    assert len(saved) == 1 and saved[0]["summary"] == "A summary"
    assert saved[0]["key_points"] == ["a", "b"]
    assert notes.delete_summary(sid) is True
