"""Idempotency claim via Redis ``SET NX EX 86400``. Owner: SEC-2.

See docs/SPEC.md §5.4 and P2-B.
Ensures a given ``payment_id`` can only be authorized for signing once.
"""

from __future__ import annotations

from typing import Any

IDEMPOTENCY_TTL_SECONDS = 86_400
IDEMPOTENCY_KEY_PREFIX = "idem:sign:"


def claim(
    payment_id: str,
    redis_client: Any,
    *,
    ttl_seconds: int = IDEMPOTENCY_TTL_SECONDS,
) -> bool:
    """Atomically claim *payment_id* for signing.

    Returns ``True`` on the first call, ``False`` on duplicates.
    """
    key = f"{IDEMPOTENCY_KEY_PREFIX}{payment_id}"
    result = redis_client.set(key, "1", nx=True, ex=ttl_seconds)
    return bool(result)


def is_claimed(payment_id: str, redis_client: Any) -> bool:
    """Return ``True`` if *payment_id* has already been claimed for signing."""
    key = f"{IDEMPOTENCY_KEY_PREFIX}{payment_id}"
    return bool(redis_client.exists(key))


def release(payment_id: str, redis_client: Any) -> None:
    """Release an idempotency claim (used on pre-dispatch internal failure)."""
    key = f"{IDEMPOTENCY_KEY_PREFIX}{payment_id}"
    redis_client.delete(key)
