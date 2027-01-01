"""Site-wide data-refresh health line (data-refresh health line)."""
from __future__ import annotations

from datetime import date, datetime, timezone, timedelta
from html import escape as e

SAST = timezone(timedelta(hours=2))
CADENCE = "weekly"
GRACE_HOURS = 24
EXPECTED_TEXT = "Expected every Friday."
STALE_NOTE = "This is past the expected refresh."
SCRIPT_SRC = "/health-line.js"


class HealthLineError(ValueError):
    """The retrieval date is missing or unusable."""


def from_retrieved(retrieved: str) -> datetime:
    """Midnight SAST on the eTenders retrieval date (the source records a date only)."""
    if not isinstance(retrieved, str) or not retrieved.strip():
        raise HealthLineError("missing eTenders retrieval date")
    try:
        day = date.fromisoformat(retrieved.strip())
    except ValueError as exc:
        raise HealthLineError(f"retrieval date is not YYYY-MM-DD: {retrieved!r}") from exc
    return datetime(day.year, day.month, day.day, 0, 0, tzinfo=SAST)


def iso_sast(when: datetime) -> str:
    return when.astimezone(SAST).isoformat(timespec="seconds")


def format_sast(when: datetime) -> str:
    local = when.astimezone(SAST)
    return f"{local.day} {local.strftime('%B %Y')}, {local.strftime('%H:%M')} SAST"


def markup(when: datetime, *, cadence: str = CADENCE, grace_hours: int = GRACE_HOURS,
           expected: str = EXPECTED_TEXT) -> str:
    iso = iso_sast(when)
    display = format_sast(when)
    return (
        f'<p class="health-line" id="data-health" role="status" data-refreshed="{e(iso)}"'
        f' data-cadence="{e(cadence)}" data-grace-hours="{grace_hours}">'
        f'<span class="health-line-label">Data last refreshed</span> '
        f'<time datetime="{e(iso)}">{e(display)}</time>.'
        f" {e(expected)}"
        f' <span class="health-line-stale-note">{e(STALE_NOTE)}</span></p>'
    )


def script_tag() -> str:
    return f'<script src="{SCRIPT_SRC}" defer></script>'
