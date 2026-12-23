"""Canonical JSON serialization for signing and audit hashing. Owner: SEC-2.

See docs/CONTRACTS.md §1 for the canonical JSON rule.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

_THREE_DP = Decimal("0.001")


def _normalize(value: Any, *, key: str | None = None) -> Any:
    """Recursively normalize values for canonical JSON serialization."""
    if key == "amount_jod" and isinstance(value, float):
        raise TypeError("amount_jod must be a 3-decimal string or Decimal, never float")
    if isinstance(value, Decimal):
        return f"{value.quantize(_THREE_DP):.3f}"
    if isinstance(value, dict):
        return {str(k): _normalize(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalize(item) for item in value]
    return value


def canonical_json(obj: Any) -> bytes:
    """Serialize *obj* to deterministic UTF-8 canonical JSON bytes.

    - Keys are sorted lexicographically.
    - Separators are compact ``(",", ":")``.
    - Non-ASCII characters (e.g. Arabic) are preserved verbatim (``ensure_ascii=False``).
    - ``Decimal`` values are formatted as strings with exactly 3 decimal places.
    - ``float`` values for ``amount_jod`` are rejected with ``TypeError``.
    """
    normalized = _normalize(obj)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
