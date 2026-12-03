"""NoteManager — notes & subjects CRUD + document ingestion."""

from __future__ import annotations

from typing import Any

from studyspark.constants import SOURCE_MANUAL, SOURCE_PDF, SOURCE_TXT
from studyspark.database.db_manager import DatabaseManager
from studyspark.models.note import Note, Subject
from studyspark.utils.pdf import extract_text_from_upload, PDFExtractionError
from studyspark.utils.text import clean_text, count_words
from studyspark.utils.time import utc_now_iso
from studyspark.utils.validation import require_non_empty, safe_filename

DEFAULT_SUBJECTS = [
    ("General", "Unsorted notes", "#6C5CE7"),
    ("Mathematics", "Numbers, algebra, calculus", "#3B82F6"),
    ("Science", "Physics, chemistry, biology", "#10B981"),
    ("History", "Past events and societies", "#F59E0B"),
    ("Literature", "Books, poetry, essays", "#EC4899"),
    ("Computer Science", "Programming and computing", "#6366F1"),
]


class NoteManager:
    """Encapsulates note + subject persistence."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self._seed_subjects()

    # ------------------------------------------------------------------
    # Subjects
    # ------------------------------------------------------------------
    def _seed_subjects(self) -> None:
        for name, desc, color in DEFAULT_SUBJECTS:
            self.db.execute(
                "INSERT OR IGNORE INTO subjects (name, description, color) VALUES (?, ?, ?)",
                (name, desc, color),
            )

    def list_subjects(self) -> list[Subject]:
        rows = self.db.query("SELECT * FROM subjects ORDER BY name")
        return [Subject.from_row(r) for r in rows]

    def get_subject(self, subject_id: int) -> Subject | None:
        row = self.db.query_one("SELECT * FROM subjects WHERE id = ?", (subject_id,))
        return Subject.from_row(row) if row else None

    def get_or_create_subject(self, name: str, description: str = "", color: str = "#6C5CE7") -> Subject:
        name = require_non_empty(name, "Subject name")
        row = self.db.query_one("SELECT * FROM subjects WHERE name = ?", (name,))
        if row:
            return Subject.from_row(row)
        new_id = self.db.execute(
            "INSERT INTO subjects (name, description, color) VALUES (?, ?, ?)",
            (name, description, color),
        )
        created = self.get_subject(new_id)
        assert created is not None
        return created

    def subject_name(self, subject_id: int | None) -> str:
        if not subject_id:
            return "General"
        subj = self.get_subject(subject_id)
        return subj.name if subj else "General"

    # ------------------------------------------------------------------
    # Notes CRUD
    # ------------------------------------------------------------------
    def create_note(
        self,
        title: str,
        content: str,
        subject: str | int | None = None,
        topic: str = "",
        source_type: str = SOURCE_MANUAL,
        source_filename: str = "",
    ) -> Note:
        note = Note(
            title=title,
            content=clean_text(content),
            subject_id=self._resolve_subject_id(subject),
            topic=(topic or "").strip(),
            source_type=source_type,
            source_filename=source_filename,
        )
        note.validate()
        note.word_count = count_words(note.content)
        now = utc_now_iso()
        new_id = self.db.execute(
            """INSERT INTO notes
               (title, content, subject_id, topic, source_type, source_filename, word_count, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                note.title, note.content, note.subject_id, note.topic,
                note.source_type, note.source_filename, note.word_count, now, now,
            ),
        )
        note.id = new_id
        note.created_at = now
        note.updated_at = now
        return note

    def get_note(self, note_id: int) -> Note | None:
        row = self.db.query_one("SELECT * FROM notes WHERE id = ?", (note_id,))
        return Note.from_row(row) if row else None

    def list_notes(
        self,
        subject_id: int | None = None,
        search: str | None = None,
        topic: str | None = None,
        limit: int | None = None,
    ) -> list[Note]:
        sql = "SELECT * FROM notes WHERE 1=1"
        params: list[Any] = []
        if subject_id is not None:
            sql += " AND subject_id = ?"
            params.append(subject_id)
        if topic:
            sql += " AND topic LIKE ?"
            params.append(f"%{topic}%")
        if search:
            sql += " AND (title LIKE ? OR content LIKE ? OR topic LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like])
        sql += " ORDER BY updated_at DESC, id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        rows = self.db.query(sql, params)
        return [Note.from_row(r) for r in rows]

    def update_note(
        self,
        note_id: int,
        title: str | None = None,
        content: str | None = None,
        subject: str | int | None = None,
        topic: str | None = None,
    ) -> Note:
        current = self.get_note(note_id)
        if current is None:
            raise ValueError(f"Note {note_id} not found.")

        new_title = current.title if title is None else title
        new_content = current.content if content is None else clean_text(content)
        new_topic = current.topic if topic is None else topic.strip()
        new_subject_id = current.subject_id if subject is None else self._resolve_subject_id(subject)

        # validate
        tmp = Note(title=new_title, content=new_content)
        tmp.validate()

        word_count = count_words(new_content)
        now = utc_now_iso()
        self.db.execute(
            """UPDATE notes
               SET title = ?, content = ?, subject_id = ?, topic = ?, word_count = ?, updated_at = ?
               WHERE id = ?""",
            (new_title.strip(), new_content, new_subject_id, new_topic, word_count, now, note_id),
        )
        updated = self.get_note(note_id)
        assert updated is not None
        return updated

    def delete_note(self, note_id: int) -> bool:
        cur_exists = self.get_note(note_id) is not None
        self.db.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        return cur_exists

    def total_notes(self) -> int:
        return self.db.count("notes")

    # ------------------------------------------------------------------
    # Document ingestion
    # ------------------------------------------------------------------
    def import_file(
        self,
        filename: str,
        data: bytes,
        subject: str | int | None = None,
        topic: str = "",
        title: str | None = None,
    ) -> Note:
        """Extract text from an uploaded PDF/TXT and persist it as a note."""
        safe_name = safe_filename(filename)
        lower = safe_name.lower()
        try:
            content = extract_text_from_upload(safe_name, data)
        except PDFExtractionError as exc:
            raise ValueError(f"Could not extract text from '{safe_name}': {exc}") from exc

        if lower.endswith(".pdf"):
            source_type = SOURCE_PDF
        elif lower.endswith(".txt") or lower.endswith(".md"):
            source_type = SOURCE_TXT
        else:
            source_type = SOURCE_TXT

        note_title = title or safe_name.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").strip() or safe_name
        return self.create_note(
            title=note_title,
            content=content,
            subject=subject,
            topic=topic,
            source_type=source_type,
            source_filename=safe_name,
        )

    # ------------------------------------------------------------------
    # Summaries persistence
    # ------------------------------------------------------------------
    def save_summary(
        self,
        note_id: int | None,
        summary: str,
        style: str = "medium",
        title: str = "",
        key_points: list[str] | None = None,
        definitions: list[dict] | None = None,
        chapters: list[dict] | None = None,
        model: str = "",
    ) -> int:
        import json

        return self.db.execute(
            """INSERT INTO summaries
               (note_id, style, title, summary, key_points, definitions, chapters, model)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                note_id, style, title, summary,
                json.dumps(key_points or []),
                json.dumps(definitions or []),
                json.dumps(chapters or []),
                model,
            ),
        )

    def list_summaries(self, note_id: int | None = None, limit: int | None = None) -> list[dict]:
        import json

        sql = "SELECT * FROM summaries"
        params: list[Any] = []
        if note_id is not None:
            sql += " WHERE note_id = ?"
            params.append(note_id)
        sql += " ORDER BY created_at DESC, id DESC"
        if limit:
            sql += f" LIMIT {int(limit)}"
        rows = self.db.query(sql, params)
        out: list[dict] = []
        for r in rows:
            d = dict(r)
            for key in ("key_points", "definitions", "chapters"):
                try:
                    d[key] = json.loads(d.get(key) or "[]")
                except json.JSONDecodeError:
                    d[key] = []
            out.append(d)
        return out

    def delete_summary(self, summary_id: int) -> bool:
        existed = self.db.query_one("SELECT id FROM summaries WHERE id = ?", (summary_id,)) is not None
        self.db.execute("DELETE FROM summaries WHERE id = ?", (summary_id,))
        return existed

    # ------------------------------------------------------------------
    def _resolve_subject_id(self, subject: str | int | None) -> int | None:
        if subject is None or subject == "":
            return self.get_or_create_subject("General").id
        if isinstance(subject, int):
            return subject
        if isinstance(subject, str):
            if subject.strip().isdigit():
                return int(subject.strip())
            return self.get_or_create_subject(subject).id
        return None
