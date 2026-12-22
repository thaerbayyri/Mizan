"""Integration tests for payroll_svc salary_batch workflow. Owner: SEC-2."""

from __future__ import annotations

import os
import uuid

import httpx
import psycopg
import pytest
import redis

from bank.common.bus import read_chain

pytestmark = pytest.mark.integration

PAYROLL_URL = os.getenv("PAYROLL_URL", "http://localhost:8004")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


def _db_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://flowguard:change-me-local-only@localhost:5432/flowguard",
    )


def test_payroll_creates_salary_batch_events() -> None:
    acc_id = f"acc-pay-{uuid.uuid4().hex[:6]}"
    with psycopg.connect(_db_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO accounts (id, kind, daily_limit_jod, balance_jod) "
                "VALUES (%s, 'company', 500000.000, 2000000.000)",
                (acc_id,),
            )
        conn.commit()

    with httpx.Client(timeout=10.0) as client:
        resp = client.post(
            f"{PAYROLL_URL}/salary-batches",
            json={
                "account_id": acc_id,
                "total_jod": "125000.000",
                "employees_count": 42,
                "actor_id": "emp-m-001",
            },
        )
        assert resp.status_code == 200
        payment_id = resp.json()["payment_id"]

    r_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    chain = read_chain(r_client, payment_id)
    assert [e.type for e in chain] == ["CREATED", "VALIDATED"]
    assert all(e.op_type == "salary_batch" and e.channel == "payroll" for e in chain)
    assert all(e.service_id == "payroll_svc" for e in chain)
