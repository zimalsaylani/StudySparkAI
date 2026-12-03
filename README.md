# 📚 StudySpark AI

**A premium, AI-powered EdTech study companion** built with **Streamlit**, **SQLite**, and **Google Gemini**.

StudySpark AI turns your notes into crisp summaries, auto-generated quizzes, flip-card flashcards, and a context-aware AI tutor — with a full learning-analytics dashboard. Clean, modern lavender + deep-purple UI, modular OOP architecture, local persistence, secure configuration, and an automated pytest suite.

> 🎓 Built for hackathon demo · **functionality 40% · UI/UX 25% · innovation 25% · presentation 10%**

---

## ✨ Features

| Area | What you get |
|------|--------------|
| **Overview / Dashboard** | Personalized welcome, total notes, quizzes completed, average score, total flashcards, study-time stats, recent activity feed, learning-progress visualization, quick access to every feature. |
| **My Notes** | Upload **PDF** + **TXT** (text extraction via PyMuPDF), add notes manually, edit, delete, organize by **subject** + **topic**, search, persistent SQLite storage. |
| **AI Summarizer** | Gemini summaries in **short / medium / detailed** styles, key points, important definitions, **chapter-wise** summaries, save generated summaries. |
| **Quiz Generator** | AI-generated **MCQs** + **short-answer** questions, **Easy / Medium / Hard**, interactive quiz UI, instant feedback, correct answers + explanations, automatic scoring, saved attempts, quiz history. |
| **Smart Flashcards** | Auto-generate cards from notes, flip-card interaction, mark **Known** / **Need Practice**, save & revisit, mastery tracking, filters. |
| **AI Study Chat** | Gemini study assistant, **context-aware** on your notes, simple explanations, follow-up questions, topic references, graceful handling of missing key / API failures. |
| **My Progress** | Total study sessions, daily + weekly activity, quiz-performance charts, subject-wise performance, completed quizzes, **weak-topic detection**, **personalized recommendations**, CSV export. |
| **Settings** | Gemini API configuration guidance, secure config management, study preferences, app information. |
| **Premium UI** | Lavender + deep purple + soft blue, off-white, rounded cards, subtle shadows, smooth transitions, gradient buttons, responsive layouts, modern sidebar, consistent design system across all 8 pages. |

**Demo mode:** with no API key, every non-AI feature works and AI features fall back to clearly-labelled offline heuristics.

---

## 🧱 Architecture (OOP + separation of concerns)

```
StudySpark AI
├── StudySparkApp            # composition root + Streamlit dispatch
│   ├── DatabaseManager      # SQLite, schema, FK, safe parameterized SQL, transactions
│   ├── NoteManager          # notes/subjects CRUD + PDF/TXT ingestion + summaries
│   ├── AIService            # Gemini wrapper: retry, structured JSON, graceful errors
│   ├── Summarizer           # summary styles, key points, definitions, chapters
│   ├── QuizGenerator        # generation, validation, scoring, attempts
│   ├── FlashcardManager     # generation, CRUD, review status, mastery
│   ├── StudySessionManager  # study-time tracking
│   └── ProgressTracker      # analytics, weak topics, recommendations
```

- **Encapsulation:** services expose small public APIs; SQL + SDK details are private.
- **Composition:** `StudySparkApp` composes services; no needless inheritance.
- **Separation of concerns:** `database/`, `ai/`, `services/`, `models/`, `pages/`, `ui/`, `utils/`.
- **Safe:** parameterized SQL, FK on, transactions, input validation, sanitized filenames.
- **Secure:** API key only from `.env`/env/secrets; never stored, shown, or logged.

### Project structure

```
StudySparkAI/
├── app.py                     # `streamlit run app.py` — sets sys.path, launches StudySparkApp
├── pyproject.toml
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── assets/                    # logo.svg, style.css
├── .streamlit/                # config.toml (theme), secrets.toml.example
├── data/                      # SQLite DB (gitignored)
├── src/studyspark/
│   ├── __init__.py
│   ├── app.py                 # StudySparkApp
│   ├── config.py              # Settings (python-dotenv, secrets-safe)
│   ├── constants.py
│   ├── ai/                    # AIService, prompts, schemas (validation), demo fallback
│   ├── database/              # DatabaseManager + schema.sql
│   ├── models/                # Note, Subject, Quiz, Question, QuizAttempt, Flashcard, StudySession, LearningProgress
│   ├── pages/                 # 8 pages
│   ├── services/              # NoteManager, Summarizer, QuizGenerator, FlashcardManager, StudySessionManager, ProgressTracker
│   ├── ui/                    # theme (CSS), components, sidebar
│   └── utils/                 # pdf, text, time, validation
└── tests/                     # pytest suite (Gemini mocked offline)
```

---

## 🗄️ Database design (SQLite)

Tables with proper relationships + foreign keys (`ON DELETE CASCADE` / `SET NULL`):

`subjects`, `notes`, `summaries`, `quizzes`, `questions`, `quiz_attempts`, `flashcards`, `study_sessions`, `learning_progress`, `chat_messages`, `app_settings`.

- **CRUD** for notes/flashcards/quizzes/subjects/settings.
- **Validation** at model + service layer.
- **Persistent** storage in `data/studyspark.db`; survives restarts.
- **Safe queries** — always parameterized; table whitelisting for dynamic names.

---

## 🔑 Gemini API setup

1. Get a key (free tier available): **https://aistudio.google.com/app/apikey**
2. Copy the example env and fill in your key:
   ```bash
   cp .env.example .env
   ```
   ```ini
   GEMINI_API_KEY=your_key_here
   GEMINI_MODEL=gemini-1.5-flash      # override if you have access to newer models
   STUDYSPARK_DEMO_MODE=true
   ```
3. **Never** commit `.env`. It's gitignored. Keys are never shown in the UI or written to logs.
4. Restart `streamlit run app.py`, then **Settings → Gemini API → Test connection**.

*Alternative:* put `GEMINI_API_KEY` in `.streamlit/secrets.toml` (see `.streamlit/secrets.toml.example`).

**No key?** Run in **demo mode** — non-AI features fully work; AI outputs are clearly-labelled offline heuristics.

---

## 🚀 Install & run

Requires **Python 3.11+**.

```bash
# 1. clone / cd into the project
cd StudySparkAI

# 2. (recommended) virtual environment
python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS / Linux:  source .venv/bin/activate

# 3. install dependencies
pip install -r requirements.txt

# 4. configure
cp .env.example .env        # then add GEMINI_API_KEY

# 5. run
streamlit run app.py
```

Open the URL Streamlit prints (usually http://localhost:8501).

---

## 🧪 Testing & QA

```bash
pytest                 # full suite
pytest -q              # quiet
python -m compileall src app.py   # syntax check
```

Coverage includes:

- **Python syntax checks** & **import checks** (every module + required classes).
- **Database initialization**, schema, **foreign keys**, **CRUD**, injection-safety, transactions, cascade.
- **Notes upload + PDF/TXT extraction** (real in-memory PDF round-trip).
- **AI response validation** (JSON extraction, quiz/flashcard/summary schema, invalid dropped).
- **Retry handling**, **rate-limit** typed errors, graceful `AINotConfiguredError`, **mocked Gemini** (no network).
- **Quiz generation + scoring** (MCQ case-insensitive, short-answer F1 + AI grading, partial credit, attempts persistence, history).
- **Flashcard** generate/CRUD/status/stats/filters.
- **Learning-progress calculations** (overview, daily/weekly, quiz performance, subject-wise, **weak topics**, recommendations, snapshots, recent activity).
- **Error handling** paths.
- **Streamlit startup** (subprocess smoke test launching `streamlit run app.py`).

All tests run **offline**; Gemini is mocked.

---

## 🔒 Security & secrets

- API key read via `python-dotenv` from `.env` / environment / Streamlit secrets.
- `.env` + `secrets.toml` are **gitignored**; `.env.example` documents required keys without values.
- Key is **never** rendered, stored in SQLite, or logged; UI shows only *Configured / Not set*.
- Parameterized SQL; `safe_filename`; no `eval`; safe JSON.

---

## 📁 Required files (verified)

`app.py` · `src/studyspark/app.py` · `src/studyspark/ai/` · `src/studyspark/database/` · `src/studyspark/models/` · `src/studyspark/pages/` · `src/studyspark/services/` · `src/studyspark/ui/` · `src/studyspark/utils/` · `assets/` · `tests/` · `.streamlit/` · `.env.example` · `.gitignore` · `pyproject.toml` · `requirements.txt` · `README.md` · `src/studyspark/__init__.py`

---

## 🩺 Troubleshooting

- **"No Gemini API key"** → add `GEMINI_API_KEY` to `.env`, restart. Demo mode still works.
- **AI errors / rate limits** → you'll see a friendly message; retry shortly; reduce question count.
- **PDF has no text** → it may be scanned images; paste content manually or use a text PDF.
- **DB issues** → delete `data/studyspark.db` to reset (data is local).
- **Streamlit not found** → `pip install streamlit`, run `streamlit run app.py` from project root.

---

## 📝 Known limitations

- Offline **demo mode** uses deterministic heuristics; AI-quality results require a real Gemini key.
- Short-answer grading uses exact/token-overlap offline, Gemini-assisted when a key is set.
- Single-user local app (no auth/cloud sync); data lives in a local SQLite file.
- OCR for scanned PDFs is not bundled; text-based PDFs are supported.
"# StudySparkAI" 
