"""Input validation helpers."""

from __future__ import annotations

import re

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def require_non_empty(value: str | None, field_name: str = "value") -> str:
    """Return a stripped string or raise ``ValueError``."""
    if value is None or not str(value).strip():
        raise ValueError(f"{field_name} cannot be empty.")
    return str(value).strip()


def clamp_int(value: int, low: int, high: int) -> int:
    """Clamp an integer into [low, high]."""
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = low
    return max(low, min(high, value))


def safe_filename(name: str, default: str = "file") -> str:
    """Sanitize a filename, preventing path traversal."""
    name = (name or "").strip().replace("\\", "/").split("/")[-1]
    name = _SAFE_FILENAME_RE.sub("_", name).strip("._")
    return name or default


def is_valid_difficulty(value: str) -> bool:
    from studyspark.constants import DIFFICULTY_LEVELS

    return value in DIFFICULTY_LEVELS
