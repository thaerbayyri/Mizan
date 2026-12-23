"""Redis Streams event bus for Flow Guard. Owner: SEC-4.

Publishes signed events to both ``events:{payment_id}`` and ``events:all``.
"""

from __future__ import annotations

import json
from typing import Any

import redis

from bank.common.contracts import Event

EVENTS_ALL_STREAM = "events:all"
STREAM_MAXLEN = 1_000_000
PAYMENT_STREAM_TTL_S = 7 * 86_400


def payment_stream_key(payment_id: str) -> str:
    return f"events:{payment_id}"


def create_redis(redis_url: str, *, socket_timeout: float = 2.0) -> redis.Redis:
    """Create a Redis client decoding responses as UTF-8 strings."""
    return redis.Redis.from_url(
        redis_url,
        decode_responses=True,
        socket_timeout=socket_timeout,
        socket_connect_timeout=socket_timeout,
    )


def publish(client: redis.Redis, event: Event) -> str:
    """XADD *event* to ``events:{payment_id}`` and ``events:all``."""
    encoded = json.dumps(event.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":"))
    fields = {"event_id": event.event_id, "payment_id": event.payment_id, "data": encoded}
    stream_key = payment_stream_key(event.payment_id)
    entry_id = client.xadd(
        stream_key,
        fields,
        maxlen=STREAM_MAXLEN,
        approximate=True,
    )
    client.expire(stream_key, PAYMENT_STREAM_TTL_S)
    client.xadd(
        EVENTS_ALL_STREAM,
        fields,
        maxlen=STREAM_MAXLEN,
        approximate=True,
    )
    return str(entry_id)


def _decode_entry(fields: dict[str, Any]) -> Event:
    raw = fields.get("data")
    if isinstance(raw, str):
        return Event.model_validate_json(raw)
    return Event.model_validate(fields)


def read_chain(client: redis.Redis, payment_id: str) -> list[Event]:
    """Read the ordered event chain for *payment_id* via XRANGE."""
    entries = client.xrange(payment_stream_key(payment_id))
    return [_decode_entry(fields) for _entry_id, fields in entries]


def ping_redis(client: redis.Redis) -> bool:
    """Return True if Redis responds to PING."""
    try:
        return bool(client.ping())
    except (redis.exceptions.RedisError, OSError):
        return False
