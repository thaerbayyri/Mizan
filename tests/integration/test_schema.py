"""Integration tests for PostgreSQL schema and least-privilege roles. Owner: SEC-3."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import psycopg
import pytest

pytestmark = pytest.mark.integration

EXPECTED_TABLES = {
    "accounts",
    "beneficiaries",
    "employees",
    "events",
    "ledger",
    "audit_log",
    "review_queue",
}


def _database_url() -> str:
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    user = os.getenv("POSTGRES_USER", "flowguard")
    password = os.getenv("POSTGRES_PASSWORD", "change-me-local-only")
    db = os.getenv("POSTGRES_DB", "flowguard")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


@pytest.fixture
def conn() -> psycopg.Connection:
    connection = psycopg.connect(_database_url(), autocommit=False)
    try:
        yield connection
    finally:
        connection.rollback()
        connection.close()


def test_tables_and_events_index_exist(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT tablename FROM pg_tables
            WHERE schemaname = 'public'
            """
        )
        tables = {row[0] for row in cur.fetchall()}
        assert EXPECTED_TABLES.issubset(tables)

        cur.execute(
            """
            SELECT indexname FROM pg_indexes
            WHERE schemaname = 'public' AND tablename = 'events'
            """
        )
        indexes = {row[0] for row in cur.fetchall()}
        assert "idx_events_payment_id_ts" in indexes


def test_iban_check_rejects_invalid_values(conn: psycopg.Connection) -> None:
    now = datetime.now(UTC)
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO beneficiaries (id, iban, first_seen) VALUES (%s, %s, %s)",
            ("ben-test-ok", "JO12CBJO0010000000000131000302", now),
        )
        with pytest.raises(psycopg.errors.CheckViolation):
            cur.execute(
                "INSERT INTO beneficiaries (id, iban, first_seen) VALUES (%s, %s, %s)",
                ("ben-test-bad", "BAD-IBAN", now),
            )


def test_audit_log_update_as_guard_app_fails(conn: psycopg.Connection) -> None:
    now = datetime.now(UTC)
    pay_id = uuid.uuid4()
    prev_hash = "0" * 64
    row_hash = "a" * 64

    with conn.cursor() as cur:
        cur.execute("SET LOCAL ROLE guard_app")
        cur.execute(
            """
            INSERT INTO audit_log
                (ts, payment_id, decision, reason_codes, request, prev_hash, hash)
            VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s, %s)
            """,
            (now, pay_id, "ALLOW", "[]", "{}", prev_hash, row_hash),
        )
        with pytest.raises((psycopg.errors.InsufficientPrivilege, psycopg.errors.RaiseException)):
            cur.execute(
                "UPDATE audit_log SET decision = 'BLOCK' WHERE hash = %s",
                (row_hash,),
            )


def test_roles_exist_and_dashboard_is_read_only(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT rolname FROM pg_roles
            WHERE rolname IN ('bank_app', 'guard_app', 'dashboard_ro')
            """
        )
        roles = {row[0] for row in cur.fetchall()}
        assert roles == {"bank_app", "guard_app", "dashboard_ro"}

        cur.execute("SET LOCAL ROLE dashboard_ro")
        cur.execute("SELECT COUNT(*) FROM accounts")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            cur.execute(
                "INSERT INTO employees (id, role) VALUES ('emp-ro-test', 'maker')",
            )
