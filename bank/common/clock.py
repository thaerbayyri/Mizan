"""Injectable clock helpers for deterministic tests. Owner: SEC-4."""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import UTC, datetime

ClockMs = Callable[[], int]


def now_utc() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(UTC)


def now_iso_ms(dt: datetime | None = None) -> str:
    """Format *dt* (or now) as UTC ISO-8601 with milliseconds and trailing ``Z``."""
    utc = now_utc() if dt is None else dt.astimezone(UTC)
    millis = utc.microsecond // 1000
    return f"{utc.strftime('%Y-%m-%dT%H:%M:%S')}.{millis:03d}Z"


def epoch_ms() -> int:
    """Return current UNIX timestamp in integer milliseconds."""
    return int(time.time() * 1000)
