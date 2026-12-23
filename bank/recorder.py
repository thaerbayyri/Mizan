"""Redis Streams consumer persisting events idempotently into PostgreSQL. Owner: SEC-4."""

from __future__ import annotations

import json
import os
import time
from typing import Any

import psycopg
import redis

from bank.common.bus import EVENTS_ALL_STREAM, create_redis
from bank.common.config import _default_database_url
from bank.common.contracts import Event

GROUP_NAME = "recorder"
CONSUMER_NAME = os.getenv("RECORDER_CONSUMER", "recorder-1")


def ensure_group(client: redis.Redis) -> None:
    """Create the consumer group on ``events:all`` if it does not already exist."""
    try:
        client.xgroup_create(EVENTS_ALL_STREAM, GROUP_NAME, id="0", mkstream=True)
    except redis.exceptions.ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise


def insert_event(conn: psycopg.Connection, event: Event) -> None:
    """Insert *event* into PostgreSQL ``events`` table idempotently."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO events (
                event_id, payment_id, type, service_id, actor_id, op_type,
                channel, amount_jod, beneficiary_id, account_id, ts, payload, sig
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s::jsonb, %s
            )
            ON CONFLICT (event_id) DO NOTHING
            """,
            (
                event.event_id,
                event.payment_id,
                event.type,
                event.service_id,
                event.actor_id,
                event.op_type,
                event.channel,
                event.amount_jod,
                event.beneficiary_id,
                event.account_id,
                event.ts,
                json.dumps(event.payload, ensure_ascii=False),
                event.sig,
            ),
        )


def process_batch(
    client: redis.Redis,
    conn: psycopg.Connection,
    *,
    count: int = 100,
    block_ms: int = 1000,
) -> int:
    """Read up to *count* messages from ``events:all``, commit to Postgres, THEN XACK."""
    response: Any = client.xreadgroup(
        GROUP_NAME,
        CONSUMER_NAME,
        {EVENTS_ALL_STREAM: ">"},
        count=count,
        block=block_ms,
    )
    if not response:
        return 0

    inserted = 0
    for _stream, messages in response:
        ack_ids: list[str] = []
        try:
            for msg_id, fields in messages:
                raw = fields.get("data")
                event = Event.model_validate_json(raw) if isinstance(raw, str) else Event(**fields)
                insert_event(conn, event)
                ack_ids.append(msg_id)
            # Commit durable DB rows BEFORE acknowledging Redis stream entries.
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        if ack_ids:
            client.xack(EVENTS_ALL_STREAM, GROUP_NAME, *ack_ids)
            inserted += len(ack_ids)
    return inserted


def run_forever() -> None:
    redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
    db_url = _default_database_url()
    if not db_url:
        raise RuntimeError("DATABASE_URL or POSTGRES_PASSWORD must be configured for recorder")
    client = create_redis(redis_url)
    ensure_group(client)

    conn: psycopg.Connection | None = None
    while True:
        try:
            if conn is None or conn.closed:
                conn = psycopg.connect(db_url, connect_timeout=3)
            process_batch(client, conn)
        except psycopg.OperationalError as exc:
            print(f"recorder DB operational error (reconnecting): {exc}", flush=True)
            if conn is not None:
                try:
                    conn.close()
                except Exception as close_exc:  # noqa: BLE001
                    print(f"recorder close error: {close_exc}", flush=True)
                conn = None
            time.sleep(1.0)
        except (redis.exceptions.RedisError, psycopg.Error, ValueError, OSError) as exc:
            print(f"recorder error: {exc}", flush=True)
            if conn is not None and not conn.closed:
                try:
                    conn.rollback()
                except Exception as rb_exc:  # noqa: BLE001
                    print(f"recorder rollback error: {rb_exc}", flush=True)
            time.sleep(1.0)


if __name__ == "__main__":
    run_forever()
