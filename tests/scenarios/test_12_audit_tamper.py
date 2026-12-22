"""Scenario 12: audit_log tamper detection (modification & deletion). Owner: SEC-3."""

from __future__ import annotations

import os
import uuid

import psycopg
import pytest

from guard.audit_log import append
from scripts.verify_audit import verify_database

pytestmark = [pytest.mark.integration, pytest.mark.scenario]


def _db_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://flowguard:change-me-local-only@localhost:5432/flowguard",
    )


def test_12_audit_tamper_detected() -> None:
    db_url = _db_url()
    with psycopg.connect(db_url) as conn:
        with conn.cursor() as cur:
            cur.execute("SET session_replication_role = replica")
            cur.execute("TRUNCATE TABLE audit_log RESTART IDENTITY")
            cur.execute("SET session_replication_role = origin")
        conn.commit()

        ids: list[int] = []
        for idx in range(50):
            row = append(
                conn,
                decision="ALLOW",
                payment_id=str(uuid.uuid4()),
                reason_codes=[],
                request={"seq": idx},
            )
            ids.append(int(row["id"]))

        ok, _ = verify_database(db_url)
        assert ok is True

        # (a) Tamper one row bypassing the trigger
        target_id = ids[24]
        with conn.cursor() as cur:
            cur.execute("SET session_replication_role = replica")
            cur.execute(
                "UPDATE audit_log SET decision = 'BLOCK' WHERE id = %s",
                (target_id,),
            )
            cur.execute("SET session_replication_role = origin")
        conn.commit()

        ok, msg = verify_database(db_url)
        assert ok is False
        assert f"id={target_id}" in msg

        # Restore decision then (b) delete one row
        with conn.cursor() as cur:
            cur.execute("SET session_replication_role = replica")
            cur.execute(
                "UPDATE audit_log SET decision = 'ALLOW' WHERE id = %s",
                (target_id,),
            )
            cur.execute("DELETE FROM audit_log WHERE id = %s", (target_id,))
            cur.execute("SET session_replication_role = origin")
        conn.commit()

        ok, msg = verify_database(db_url)
        assert ok is False
        assert f"id={target_id + 1}" in msg
