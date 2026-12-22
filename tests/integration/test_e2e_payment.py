"""Integration test: end-to-end payment flow in legacy mode. Owner: SEC-4."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import httpx
import psycopg
import pytest
import redis

from bank.common.bus import read_chain
from bank.common.signing import load_registry, verify_event

pytestmark = pytest.mark.integration

PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://localhost:8001")
APPROVALS_URL = os.getenv("APPROVALS_URL", "http://localhost:8002")
LIMITS_URL = os.getenv("LIMITS_URL", "http://localhost:8003")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


def _db_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://flowguard:change-me-local-only@localhost:5432/flowguard",
    )


def test_e2e_payment_legacy_mode() -> None:
    acc_id = f"acc-e2e-{uuid.uuid4().hex[:6]}"
    ben_id = f"ben-e2e-{uuid.uuid4().hex[:6]}"
    maker = "emp-m-e2e"
    checker = "emp-c-e2e"

    with psycopg.connect(_db_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO accounts (id, kind, daily_limit_jod, balance_jod) "
                "VALUES (%s, 'company', 100000.000, 500000.000) ON CONFLICT DO NOTHING",
                (acc_id,),
            )
            cur.execute(
                "INSERT INTO beneficiaries (id, iban, first_seen, is_attacker) "
                "VALUES (%s, 'JO12CBJO0010000000000131000302', %s, FALSE) ON CONFLICT DO NOTHING",
                (ben_id, datetime.now(UTC)),
            )
            cur.execute(
                "INSERT INTO employees (id, role) VALUES (%s, 'maker') ON CONFLICT DO NOTHING",
                (maker,),
            )
            cur.execute(
                "INSERT INTO employees (id, role) VALUES (%s, 'checker') ON CONFLICT DO NOTHING",
                (checker,),
            )
        conn.commit()

    with httpx.Client(timeout=10.0) as client:
        r_create = client.post(
            f"{PAYMENTS_URL}/payments",
            json={
                "account_id": acc_id,
                "beneficiary_id": ben_id,
                "amount_jod": "1500.000",
                "channel": "cliq",
                "actor_id": maker,
            },
        )
        assert r_create.status_code == 200
        payment_id = r_create.json()["payment_id"]

        r_approve = client.post(
            f"{APPROVALS_URL}/payments/{payment_id}/approve",
            json={"actor_id": checker},
        )
        assert r_approve.status_code == 200

        r_limits = client.post(f"{LIMITS_URL}/payments/{payment_id}/check-limits")
        assert r_limits.status_code == 200

    r_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    chain = read_chain(r_client, payment_id)
    assert [e.type for e in chain] == ["CREATED", "VALIDATED", "APPROVED", "LIMIT_CHECKED"]

    registry = load_registry("infra/keys/registry.json")
    assert all(verify_event(e, registry) for e in chain)
