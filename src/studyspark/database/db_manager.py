"""DatabaseManager — safe, parameterized SQLite access.

Responsibilities
----------------
* create/connect to the SQLite database and initialize schema;
* enable foreign keys on every connection;
* thread-local connections (Streamlit runs scripts across threads);
* parameterized queries (no string interpolation of values);
* transactional helper context manager;
* convenience ``query`` / ``query_one`` / ``execute`` APIs.
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class DatabaseError(Exception):
    """Wraps sqlite3 errors with context."""


class DatabaseManager:
    """Encapsulates SQLite connection management and safe queries."""

    def __init__(self, db_path: str | Path, schema_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path)
        self.schema_path = Path(schema_path) if schema_path else SCHEMA_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self.init_schema()

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------
    def connect(self) -> sqlite3.Connection:
        """Return a thread-local connection with foreign keys + row factory."""
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA busy_timeout = 5000;")
            self._local.conn = conn
        return conn

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn is not None:
            conn.close()
            self._local.conn = None

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    def init_schema(self) -> None:
        """Create tables/indexes if they don't exist."""
        sql = self.schema_path.read_text(encoding="utf-8")
        conn = self.connect()
        try:
            conn.executescript(sql)
            conn.commit()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to initialize schema: {exc}") from exc

    # ------------------------------------------------------------------
    # Transactions
    # ------------------------------------------------------------------
    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Run a block atomically; commit on success, rollback on error."""
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # ------------------------------------------------------------------
    # Queries (always parameterized)
    # ------------------------------------------------------------------
    def execute(self, sql: str, params: Sequence[Any] | None = None) -> int:
        """Execute a write; return lastrowid. Commits."""
        conn = self.connect()
        try:
            cur = conn.execute(sql, params or [])
            conn.commit()
            return int(cur.lastrowid or 0)
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Execute failed: {exc} | sql={sql!r}") from exc

    def executemany(self, sql: str, rows: Iterable[Sequence[Any]]) -> None:
        conn = self.connect()
        try:
            conn.executemany(sql, list(rows))
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Executemany failed: {exc} | sql={sql!r}") from exc

    def query(self, sql: str, params: Sequence[Any] | None = None) -> list[sqlite3.Row]:
        """Return all matching rows."""
        conn = self.connect()
        try:
            cur = conn.execute(sql, params or [])
            return cur.fetchall()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Query failed: {exc} | sql={sql!r}") from exc

    def query_one(self, sql: str, params: Sequence[Any] | None = None) -> sqlite3.Row | None:
        """Return the first matching row or None."""
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def scalar(self, sql: str, params: Sequence[Any] | None = None, default: Any = None) -> Any:
        """Return the first column of the first row."""
        row = self.query_one(sql, params)
        if row is None:
            return default
        value = row[0]
        return value if value is not None else default

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------
    def table_names(self) -> list[str]:
        rows = self.query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        )
        return [r[0] for r in rows]

    def count(self, table: str) -> int:
        # table name cannot be parameterized; whitelist against known tables.
        if table not in self.table_names():
            raise DatabaseError(f"Unknown table: {table!r}")
        return int(self.scalar(f"SELECT COUNT(*) FROM {table}", default=0))

    def foreign_keys_enabled(self) -> bool:
        return bool(self.scalar("PRAGMA foreign_keys", default=0))
