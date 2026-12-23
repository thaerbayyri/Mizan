"""Shared deterministic helpers for the Flow Guard simulator. Owner: AI-1."""

from __future__ import annotations

import random
import re
import string
from datetime import UTC, datetime, timedelta, timezone, tzinfo
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

IBAN_RE = re.compile(r"^JO[0-9]{2}[A-Z]{4}[0-9]{22}$")
_THREE_DP = Decimal("0.001")

# Jordan permanently observes UTC+3 (no DST since Oct 2022).
try:
    AMMAN_TZ: tzinfo = ZoneInfo("Asia/Amman")
except ZoneInfoNotFoundError:
    AMMAN_TZ = timezone(timedelta(hours=3), name="Asia/Amman")

# Python weekday(): Mon=0..Thu=3, Fri=4, Sat=5, Sun=6 -> Sun..Thu are {6, 0, 1, 2, 3}.
BUSINESS_WEEKDAYS: frozenset[int] = frozenset({6, 0, 1, 2, 3})
BUSINESS_START_HOUR = 8
BUSINESS_END_HOUR = 16


def make_rng(seed: int = 42) -> random.Random:
    """Create a deterministic isolated ``random.Random`` instance."""
    return random.Random(seed)


def generate_jordanian_iban(rng: random.Random) -> str:
    """Generate a valid-format Jordanian IBAN: ``JO`` + 2 digits + 4 uppercase + 22 digits."""
    check = "".join(rng.choices(string.digits, k=2))
    bank_code = "".join(rng.choices(string.ascii_uppercase, k=4))
    account_num = "".join(rng.choices(string.digits, k=22))
    return f"JO{check}{bank_code}{account_num}"


def to_amman(dt: datetime) -> datetime:
    """Convert a timezone-aware datetime to Asia/Amman local time."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(AMMAN_TZ)


def is_business_hours(dt: datetime) -> bool:
    """Return True if *dt* falls within Sun–Thu 08:00–16:00 Asia/Amman."""
    local = to_amman(dt)
    if local.weekday() not in BUSINESS_WEEKDAYS:
        return False
    return BUSINESS_START_HOUR <= local.hour < BUSINESS_END_HOUR


def format_utc_ts(dt: datetime) -> str:
    """Format *dt* as UTC ISO-8601 with milliseconds and trailing ``Z``."""
    utc = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    millis = utc.microsecond // 1000
    return f"{utc.strftime('%Y-%m-%dT%H:%M:%S')}.{millis:03d}Z"


def format_jod(amount: Decimal) -> str:
    """Format a Decimal JOD amount as a string with exactly 3 decimal places."""
    return f"{amount.quantize(_THREE_DP):.3f}"
