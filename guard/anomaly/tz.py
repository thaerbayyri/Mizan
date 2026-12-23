"""Stdlib Asia/Amman timezone helpers for guard/anomaly (no simulator import). Owner: AI-3."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    AMMAN_TZ: ZoneInfo | timezone = ZoneInfo("Asia/Amman")
except ZoneInfoNotFoundError:  # pragma: no cover - fallback when tzdata missing
    AMMAN_TZ = timezone(timedelta(hours=3))

BUSINESS_WEEKDAYS: frozenset[int] = frozenset({6, 0, 1, 2, 3})  # Sun..Thu
PRE_SIGN_EVENT_TYPES: frozenset[str] = frozenset(
    {"CREATED", "VALIDATED", "APPROVED", "LIMIT_CHECKED"}
)


def to_amman(dt: datetime) -> datetime:
    """Convert a datetime (naive assumed UTC) to Asia/Amman local time."""
    utc_dt = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    return utc_dt.astimezone(AMMAN_TZ)


def is_business_hours(dt: datetime) -> bool:
    """Return True if *dt* falls within Sun–Thu 08:00–16:00 Asia/Amman."""
    local = to_amman(dt)
    if local.weekday() not in BUSINESS_WEEKDAYS:
        return False
    return 8 <= local.hour < 16
