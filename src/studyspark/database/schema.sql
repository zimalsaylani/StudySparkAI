-- =====================================================================
-- StudySpark AI — SQLite schema
-- Foreign keys are enabled per-connection in DatabaseManager.
-- =====================================================================

CREATE TABLE IF NOT EXISTS subjects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    color       TEXT NOT NULL DEFAULT '#6C5CE7',
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS notes (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    content         TEXT NOT NULL DEFAULT '',
    subject_id      INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
    topic           TEXT NOT NULL DEFAULT '',
    source_type     TEXT NOT NULL DEFAULT 'manual',
    source_filename TEXT NOT NULL DEFAULT '',
    word_count      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_notes_subject ON notes(subject_id);
CREATE INDEX IF NOT EXISTS idx_notes_topic ON notes(topic);

CREATE TABLE IF NOT EXISTS summaries (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id    INTEGER REFERENCES notes(id) ON DELETE CASCADE,
    style      TEXT NOT NULL DEFAULT 'medium',
    title      TEXT NOT NULL DEFAULT '',
    summary    TEXT NOT NULL,
    key_points TEXT NOT NULL DEFAULT '[]',
    definitions TEXT NOT NULL DEFAULT '[]',
    chapters   TEXT NOT NULL DEFAULT '[]',
    model      TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_summaries_note ON summaries(note_id);

CREATE TABLE IF NOT EXISTS quizzes (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id       INTEGER REFERENCES notes(id) ON DELETE SET NULL,
    title         TEXT NOT NULL,
    topic         TEXT NOT NULL DEFAULT '',
    difficulty    TEXT NOT NULL DEFAULT 'Medium',
    question_type TEXT NOT NULL DEFAULT 'mcq',
    num_questions INTEGER NOT NULL DEFAULT 0,
    source        TEXT NOT NULL DEFAULT '',
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS questions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id       INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    type          TEXT NOT NULL DEFAULT 'mcq',
    question      TEXT NOT NULL,
    options       TEXT NOT NULL DEFAULT '[]',
    correct_answer TEXT NOT NULL,
    explanation   TEXT NOT NULL DEFAULT '',
    topic         TEXT NOT NULL DEFAULT '',
    difficulty    TEXT NOT NULL DEFAULT 'Medium',
    order_index   INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_questions_quiz ON questions(quiz_id);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id          INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    score            REAL NOT NULL DEFAULT 0,
    total            INTEGER NOT NULL DEFAULT 0,
    percentage       REAL NOT NULL DEFAULT 0,
    correct_count    INTEGER NOT NULL DEFAULT 0,
    answers          TEXT NOT NULL DEFAULT '[]',
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    started_at       TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_attempts_quiz ON quiz_attempts(quiz_id);
CREATE INDEX IF NOT EXISTS idx_attempts_completed ON quiz_attempts(completed_at);

CREATE TABLE IF NOT EXISTS flashcards (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id       INTEGER REFERENCES notes(id) ON DELETE CASCADE,
    front         TEXT NOT NULL,
    back          TEXT NOT NULL,
    topic         TEXT NOT NULL DEFAULT '',
    subject       TEXT NOT NULL DEFAULT '',
    status        TEXT NOT NULL DEFAULT 'new',
    review_count  INTEGER NOT NULL DEFAULT 0,
    last_reviewed TEXT,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_flashcards_note ON flashcards(note_id);
CREATE INDEX IF NOT EXISTS idx_flashcards_status ON flashcards(status);

CREATE TABLE IF NOT EXISTS study_sessions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    activity         TEXT NOT NULL DEFAULT 'study',
    subject          TEXT NOT NULL DEFAULT '',
    topic            TEXT NOT NULL DEFAULT '',
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    note_id          INTEGER REFERENCES notes(id) ON DELETE SET NULL,
    started_at       TEXT NOT NULL DEFAULT (datetime('now')),
    ended_at         TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_sessions_started ON study_sessions(started_at);

CREATE TABLE IF NOT EXISTS learning_progress (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    subject     TEXT NOT NULL DEFAULT 'General',
    topic       TEXT NOT NULL DEFAULT '',
    metric      TEXT NOT NULL,
    value       REAL NOT NULL DEFAULT 0,
    recorded_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_progress_metric ON learning_progress(metric);
CREATE INDEX IF NOT EXISTS idx_progress_recorded ON learning_progress(recorded_at);

CREATE TABLE IF NOT EXISTS chat_messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role       TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_chat_session ON chat_messages(session_id);

CREATE TABLE IF NOT EXISTS app_settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL DEFAULT ''
);
