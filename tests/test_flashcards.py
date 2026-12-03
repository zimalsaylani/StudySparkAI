"""Flashcard operations tests."""

from __future__ import annotations

import pytest

from studyspark.constants import CARD_KNOWN, CARD_NEEDS_PRACTICE, CARD_NEW

SAMPLE = (
    "Mitochondria is the powerhouse of the cell. "
    "Mitochondria produce ATP through cellular respiration. "
    "The nucleus contains the cell's DNA. "
    "Ribosomes synthesize proteins. "
    "The cell membrane controls what enters and exits."
)


def test_generate_flashcards_demo(flashcards):
    cards = flashcards.generate_flashcards(SAMPLE, num_cards=4)
    assert len(cards) >= 1
    for c in cards:
        assert c.front and c.back


def test_generate_and_persist(flashcards, notes):
    note = notes.create_note("Cells", SAMPLE, subject="Science")
    cards = flashcards.generate_flashcards(SAMPLE, num_cards=3, note_id=note.id, subject="Science", persist=True)
    assert all(c.id is not None for c in cards)
    listed = flashcards.list_cards(note_id=note.id)
    assert len(listed) == len(cards)


def test_create_get_update_delete(flashcards):
    from studyspark.models.flashcard import Flashcard

    cid = flashcards.create_card(Flashcard(front="Q", back="A", topic="t"))
    assert flashcards.get_card(cid).front == "Q"
    flashcards.update_card(cid, front="Q2", back="A2")
    assert flashcards.get_card(cid).back == "A2"
    assert flashcards.delete_card(cid) is True
    assert flashcards.get_card(cid) is None


def test_create_card_validation(flashcards):
    from studyspark.models.flashcard import Flashcard

    with pytest.raises(ValueError):
        flashcards.create_card(Flashcard(front="", back="A"))
    with pytest.raises(ValueError):
        flashcards.create_card(Flashcard(front="Q", back=""))


def test_mark_status(flashcards):
    from studyspark.models.flashcard import Flashcard

    cid = flashcards.create_card(Flashcard(front="Q", back="A"))
    card = flashcards.mark_status(cid, CARD_KNOWN)
    assert card.status == CARD_KNOWN and card.review_count == 1 and card.last_reviewed
    card = flashcards.mark_status(cid, CARD_NEEDS_PRACTICE)
    assert card.status == CARD_NEEDS_PRACTICE and card.review_count == 2


def test_invalid_status(flashcards):
    from studyspark.models.flashcard import Flashcard

    cid = flashcards.create_card(Flashcard(front="Q", back="A"))
    with pytest.raises(ValueError):
        flashcards.mark_status(cid, "bogus")


def test_filter_by_status(flashcards):
    from studyspark.models.flashcard import Flashcard

    a = flashcards.create_card(Flashcard(front="a", back="1"))
    flashcards.create_card(Flashcard(front="b", back="2"))
    flashcards.mark_status(a, CARD_KNOWN)
    assert len(flashcards.list_cards(status=CARD_KNOWN)) == 1
    assert len(flashcards.list_cards(status=CARD_NEW)) == 1


def test_stats(flashcards):
    from studyspark.models.flashcard import Flashcard

    a = flashcards.create_card(Flashcard(front="a", back="1"))
    flashcards.create_card(Flashcard(front="b", back="2"))
    flashcards.mark_status(a, CARD_KNOWN)
    s = flashcards.stats()
    assert s["total"] == 2 and s["known"] == 1 and s["new"] == 1
    assert s["mastery_percent"] == 50


def test_total_flashcards(flashcards):
    from studyspark.models.flashcard import Flashcard

    flashcards.create_card(Flashcard(front="a", back="1"))
    assert flashcards.total_flashcards() == 1


def test_generate_empty_raises(flashcards):
    with pytest.raises(ValueError):
        flashcards.generate_flashcards("   ")
