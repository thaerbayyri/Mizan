"""Scenario 12: audit_log tamper detection (modification & deletion). Owner: SEC-3.

Uses an isolated temporary PostgreSQL schema so the shared live audit_log is never truncated.
"""

from __future__ import annotations

import os
import uuid

import psycopg
import pytest
from psycopg.rows import dict_row

from guard.audit_log import append, verify_rows

pytestmark = [pytest.mark.integration, pytest.mark.scenario]


def _db_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://flowguard:change-me-local-only@127.0.0.1:5432/flowguard",
    )


def _fetch_all(conn: psycopg.Connection) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, ts, payment_id, decision, reason_codes, request, prev_hash, hash "
            "FROM audit_log ORDER BY id ASC"
        )
        return list(cur.fetchall())


def test_12_audit_tamper_detected() -> None:
    db_url = _db_url()
    schema = f"test_s12_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(db_url, row_factory=dict_row) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(f"CREATE SCHEMA {schema}")
                cur.execute(f"SET search_path TO {schema}")
                cur.execute(
                    """
                    CREATE TABLE audit_log (
                        id BIGSERIAL PRIMARY KEY,
                        ts TIMESTAMPTZ NOT NULL,
                        payment_id UUID,
                        decision TEXT,
                        reason_codes JSONB NOT NULL,
                        request JSONB NOT NULL,
                        prev_hash CHAR(64) NOT NULL,
                        hash CHAR(64) NOT NULL UNIQUE
                    )
                    """
                )
            conn.commit()

            ids: list[int] = []
            for idx in range(25):
                row = append(
                    conn,
                    decision="ALLOW",
                    payment_id=str(uuid.uuid4()),
                    reason_codes=[],
                    request={"seq": idx},
                )
                ids.append(int(row["id"]))

            ok, _ = verify_rows(_fetch_all(conn))
            assert ok is True

            # (a) Tamper one row
            target_id = ids[12]
            with conn.cursor() as cur:
                cur.execute("UPDATE audit_log SET decision = 'BLOCK' WHERE id = %s", (target_id,))
            conn.commit()

            ok, msg = verify_rows(_fetch_all(conn))
            assert ok is False
            assert f"id={target_id}" in msg

            # Restore decision then (b) delete one row
            with conn.cursor() as cur:
                cur.execute("UPDATE audit_log SET decision = 'ALLOW' WHERE id = %s", (target_id,))
                cur.execute("DELETE FROM audit_log WHERE id = %s", (target_id,))
            conn.commit()

            ok, msg = verify_rows(_fetch_all(conn))
            assert ok is False
            assert f"id={target_id + 1}" in msg
        finally:
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute("SET search_path TO public")
                cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
            conn.commit()
