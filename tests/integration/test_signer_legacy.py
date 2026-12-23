"""Integration tests for signer_gateway in legacy mode. Owner: SEC-1."""

from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import httpx
import psycopg
import pytest
import redis

from bank.common.bus import read_chain

pytestmark = pytest.mark.integration

SIGNER_URL = os.getenv("SIGNER_URL", "http://localhost:8005")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


def _db_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://flowguard:change-me-local-only@localhost:5432/flowguard",
    )


def test_signer_legacy_debits_prevents_double_and_tracks_loss() -> None:
    acc_id = f"acc-sig-{uuid.uuid4().hex[:6]}"
    ben_norm = f"ben-norm-{uuid.uuid4().hex[:6]}"
    ben_atk = f"ben-atk-{uuid.uuid4().hex[:6]}"
    pay_norm = str(uuid.uuid4())
    pay_atk = str(uuid.uuid4())

    with psycopg.connect(_db_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO accounts (id, kind, daily_limit_jod, balance_jod) "
                "VALUES (%s, 'company', 100000.000, 10000.000)",
                (acc_id,),
            )
            cur.execute(
                "INSERT INTO beneficiaries (id, iban, first_seen, is_attacker) "
                "VALUES (%s, 'JO12CBJO0010000000000131000302', %s, FALSE)",
                (ben_norm, datetime.now(UTC)),
            )
            cur.execute(
                "INSERT INTO beneficiaries (id, iban, first_seen, is_attacker) "
                "VALUES (%s, 'JO12CBJO0010000000000131000303', %s, TRUE)",
                (ben_atk, datetime.now(UTC)),
            )
        conn.commit()

    with httpx.Client(timeout=10.0) as client:
        try:
            stats_resp = client.get(f"{SIGNER_URL}/stats").json()
        except httpx.ConnectError:
            pytest.skip(
                "Legacy signer port 8005 is not exposed (stack is running in hardened guarded mode)"
            )
        if stats_resp.get("mode") != "legacy":
            pytest.skip("Signer is not running in legacy mode")
        loss_before = Decimal(stats_resp["loss_jod"])

        r1 = client.post(
            f"{SIGNER_URL}/sign",
            json={
                "payment_id": pay_norm,
                "account_id": acc_id,
                "beneficiary_id": ben_norm,
                "amount_jod": "1000.000",
                "channel": "cliq",
                "op_type": "outgoing_transfer",
            },
        )
        assert r1.status_code == 200

        # Double sign -> 409
        r_dup = client.post(
            f"{SIGNER_URL}/sign",
            json={
                "payment_id": pay_norm,
                "account_id": acc_id,
                "beneficiary_id": ben_norm,
                "amount_jod": "1000.000",
                "channel": "cliq",
                "op_type": "outgoing_transfer",
            },
        )
        assert r_dup.status_code == 409

        # Attacker payment counts toward loss_jod
        r_atk = client.post(
            f"{SIGNER_URL}/sign",
            json={
                "payment_id": pay_atk,
                "account_id": acc_id,
                "beneficiary_id": ben_atk,
                "amount_jod": "2500.000",
                "channel": "swift",
                "op_type": "outgoing_transfer",
            },
        )
        assert r_atk.status_code == 200

        loss_after = Decimal(client.get(f"{SIGNER_URL}/stats").json()["loss_jod"])
        assert loss_after - loss_before == Decimal("2500.000")

    r_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    chain = read_chain(r_client, pay_norm)
    assert [e.type for e in chain] == ["SIGNED", "SETTLED"]

    with psycopg.connect(_db_url()) as conn, conn.cursor() as cur:
        cur.execute("SELECT balance_jod FROM accounts WHERE id = %s", (acc_id,))
        balance = Decimal(str(cur.fetchone()[0]))
        assert balance == Decimal("6500.000")
