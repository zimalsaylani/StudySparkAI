"""Time helpers (UTC ISO-8601 strings, date math)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Current UTC time as ISO-8601 string (no microseconds)."""
    return utc_now().replace(microsecond=0).isoformat()


def today_iso() -> str:
    """Current UTC date as YYYY-MM-DD."""
    return utc_now().date().isoformat()


def days_ago_iso(days: int) -> str:
    """ISO timestamp ``days`` ago (UTC)."""
    return (utc_now() - timedelta(days=days)).replace(microsecond=0).isoformat()


def date_only(iso_ts: str | None) -> str | None:
    """Extract YYYY-MM-DD from an ISO timestamp."""
    if not iso_ts:
        return None
    return iso_ts.split("T", 1)[0].split(" ", 1)[0]


def humanize_duration(seconds: int | float) -> str:
    """Render seconds as e.g. ``1h 23m`` or ``45s``."""
    seconds = int(seconds or 0)
    if seconds < 60:
        return f"{seconds}s"
    minutes, sec = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes}m" + (f" {sec}s" if sec else "")
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h" + (f" {minutes}m" if minutes else "")
