"""Application configuration.

Loads environment variables (from a ``.env`` file and the process environment)
with :mod:`dotenv`, exposes a typed :class:`Settings` object, and guarantees
local data directories exist. Secrets are *never* printed, logged, or persisted
by this module.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

try:  # python-dotenv is a declared dependency, but degrade gracefully.
    from dotenv import find_dotenv, load_dotenv
except Exception:  # pragma: no cover - dotenv always installed in prod
    def load_dotenv(*_args, **_kwargs):  # type: ignore
        return False

    def find_dotenv(*_args, **_kwargs):  # type: ignore
        return ""

log = logging.getLogger("studyspark.config")

ROOT_DIR = Path(__file__).resolve().parents[2]  # repo root (contains app.py)
DEFAULT_DATA_DIR = ROOT_DIR / "data"
DEFAULT_DB_NAME = "studyspark.db"


def _load_env() -> None:
    """Load ``.env`` from the project root if present (does not override env)."""
    env_path = ROOT_DIR / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)
    else:
        found = find_dotenv(usecwd=True)
        if found:
            load_dotenv(found, override=False)


def _truthy(value: str | None, default: bool = False) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "y", "t"}

def _get_config_value(name: str, default=None):
    value = os.environ.get(name)

    if value:
        return value

    try:
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default

    
@dataclass
class Settings:
    """Typed runtime configuration."""

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    demo_mode: bool = True
    data_dir: Path = field(default_factory=lambda: DEFAULT_DATA_DIR)
    db_path: Path = field(default_factory=lambda: DEFAULT_DATA_DIR / DEFAULT_DB_NAME)
    user_name: str = ""
    log_level: str = "INFO"
    root_dir: Path = field(default_factory=lambda: ROOT_DIR)

    # ------------------------------------------------------------------
    @classmethod
    def from_env(cls) -> "Settings":
        _load_env()

        api_key = (
            _get_config_value("GEMINI_API_KEY")
            or _get_config_value("GOOGLE_API_KEY")
            or None
        )
        if api_key is not None:
            api_key = api_key.strip() or None

        model = str(
            _get_config_value("GEMINI_MODEL", "gemini-3.5-flash-lite")
        ).strip()

        data_dir_raw = os.environ.get("STUDYSPARK_DATA_DIR", "").strip()
        data_dir = Path(data_dir_raw) if data_dir_raw else DEFAULT_DATA_DIR
        if not data_dir.is_absolute():
            data_dir = (ROOT_DIR / data_dir).resolve()

        db_raw = os.environ.get("STUDYSPARK_DB_PATH", "").strip()
        if db_raw:
            db_path = Path(db_raw)
            if not db_path.is_absolute():
                db_path = (ROOT_DIR / db_path).resolve()
        else:
            db_path = data_dir / DEFAULT_DB_NAME

        return cls(
            gemini_api_key=api_key,
            gemini_model=model,
            demo_mode=_truthy(
    str(_get_config_value("STUDYSPARK_DEMO_MODE", "false")),
    default=False,
),
            data_dir=data_dir,
            db_path=db_path,
            user_name=_get_config_value("STUDYSPARK_USER_NAME", "").strip(),
            log_level=_get_config_value("STUDYSPARK_LOG_LEVEL", "INFO").strip() or "INFO",
        )

    # ------------------------------------------------------------------
    def __post_init__(self) -> None:
        self.ensure_dirs()

    def ensure_dirs(self) -> None:
        """Create data directory (and DB parent) if missing."""
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:  # pragma: no cover
            log.warning("Could not create data directory: %s", exc)

    # ------------------------------------------------------------------
    @property
    def api_key_configured(self) -> bool:
        """True if a (non-empty) Gemini API key is available. Never reveals it."""
        return bool(self.gemini_api_key)

    @property
    def ai_available(self) -> bool:
        """Whether real Gemini calls can be attempted."""
        return self.api_key_configured

    def masked_key_status(self) -> str:
        """Human-readable, secret-free status for the UI."""
        return "Configured ✅" if self.api_key_configured else "Not configured ⚠️"

    def safe_summary(self) -> dict[str, str | bool]:
        """Non-sensitive snapshot for display. Contains NO secrets."""
        return {
            "app": "StudySpark AI",
            "model": self.gemini_model,
            "api_key": self.masked_key_status(),
            "demo_mode": self.demo_mode,
            "database": str(self.db_path),
        }


def configure_logging(level: str | None = None) -> None:
    """Configure root logging without ever emitting secrets."""
    logging.basicConfig(
        level=(level or "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
