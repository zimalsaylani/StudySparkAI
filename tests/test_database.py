"""Database initialization + CRUD + safety tests."""

from __future__ import annotations

import sqlite3

import pytest

from studyspark.database.db_manager import DatabaseManager, DatabaseError

REQUIRED_TABLES = {
    "notes", "subjects", "quizzes", "questions", "quiz_attempts",
    "flashcards", "study_sessions", "learning_progress",
}


def test_schema_initializes(db):
    tables = set(db.table_names())
    assert REQUIRED_TABLES.issubset(tables)


def test_db_file_persisted(tmp_path):
    p = tmp_path / "persist.db"
    d = DatabaseManager(p)
    d.execute("INSERT INTO subjects (name) VALUES (?)", ("X",))
    d.close()
    assert p.exists()
    d2 = DatabaseManager(p)
    assert d2.scalar("SELECT COUNT(*) FROM subjects WHERE name = ?", ("X",)) == 1
    d2.close()


def test_foreign_keys_enabled(db):
    assert db.foreign_keys_enabled() is True


def test_crud_roundtrip(db):
    sid = db.execute("INSERT INTO subjects (name) VALUES (?)", ("Science",))
    nid = db.execute(
        "INSERT INTO notes (title, content, subject_id) VALUES (?, ?, ?)",
        ("Cell", "Cells are the basic unit of life.", sid),
    )
    row = db.query_one("SELECT * FROM notes WHERE id = ?", (nid,))
    assert row["title"] == "Cell"
    assert row["subject_id"] == sid

    db.execute("UPDATE notes SET title = ? WHERE id = ?", ("Cell biology", nid))
    assert db.scalar("SELECT title FROM notes WHERE id = ?", (nid,)) == "Cell biology"

    db.execute("DELETE FROM notes WHERE id = ?", (nid,))
    assert db.query_one("SELECT * FROM notes WHERE id = ?", (nid,)) is None


def test_parameterized_query_prevents_injection(db):
    db.execute("INSERT INTO subjects (name) VALUES (?)", ("Safe",))
    # attempt SQL injection via a bound parameter — should match nothing, not drop tables
    malicious = "Safe'; DROP TABLE subjects;--"
    rows = db.query("SELECT * FROM subjects WHERE name = ?", (malicious,))
    assert rows == []
    assert "subjects" in db.table_names()


def test_foreign_key_constraint_enforced(db):
    with pytest.raises(DatabaseError):
        db.execute("INSERT INTO notes (title, content, subject_id) VALUES (?, ?, ?)",
                   ("orphan", "x", 999999))


def test_cascade_delete(db):
    nid = db.execute("INSERT INTO notes (title, content) VALUES (?, ?)", ("N", "c"))
    db.execute("INSERT INTO flashcards (note_id, front, back) VALUES (?, ?, ?)", (nid, "f", "b"))
    db.execute("DELETE FROM notes WHERE id = ?", (nid,))
    assert db.scalar("SELECT COUNT(*) FROM flashcards WHERE note_id = ?", (nid,)) == 0


def test_transaction_rollback(db):
    before = db.scalar("SELECT COUNT(*) FROM subjects", default=0)
    with pytest.raises(RuntimeError):
        with db.transaction() as conn:
            conn.execute("INSERT INTO subjects (name) VALUES ('temp')")
            raise RuntimeError("boom")
    after = db.scalar("SELECT COUNT(*) FROM subjects", default=0)
    assert before == after


def test_count_whitelist_rejects_unknown_table(db):
    with pytest.raises(DatabaseError):
        db.count("not_a_table"); db.count("subjects; DROP TABLE subjects")
