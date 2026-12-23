"""Integration test: end-to-end bank payment event chain across bank_net. Owner: SEC-4."""

from __future__ import annotations

import json
import os
import subprocess
import uuid
from datetime import UTC, datetime

import psycopg
import pytest

from bank.common.contracts import Event
from bank.common.signing import load_registry, verify_event

pytestmark = pytest.mark.integration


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

    script = (
        "import json, os, sys, httpx\n"
        "from bank.common.bus import create_redis, read_chain\n"
        "cfg = json.loads(sys.stdin.read())\n"
        "headers = {'X-Bank-Token': os.getenv('BANK_API_TOKEN', '')}\n"
        "with httpx.Client(timeout=10.0) as client:\n"
        "    r1 = client.post('http://127.0.0.1:8000/payments', headers=headers, json={\n"
        "        'account_id': cfg['acc_id'], 'beneficiary_id': cfg['ben_id'],\n"
        "        'amount_jod': '1500.000', 'channel': 'cliq', 'actor_id': cfg['maker'],\n"
        "    })\n"
        "    assert r1.status_code == 200, r1.text\n"
        "    pid = r1.json()['payment_id']\n"
        "    r2 = client.post(f'http://approvals_svc:8000/payments/{pid}/approve', headers=headers, json={'actor_id': cfg['checker']})\n"
        "    assert r2.status_code == 200, r2.text\n"
        "    r3 = client.post(f'http://limits_svc:8000/payments/{pid}/check-limits', headers=headers)\n"
        "    assert r3.status_code == 200, r3.text\n"
        "r = create_redis(os.environ['REDIS_URL'])\n"
        "chain = [e.model_dump() for e in read_chain(r, pid)]\n"
        "print(json.dumps({'payment_id': pid, 'chain': chain}))\n"
    )
    proc = subprocess.run(
        ["docker", "compose", "exec", "-T", "payments_svc", "python", "-c", script],
        input=json.dumps({"acc_id": acc_id, "ben_id": ben_id, "maker": maker, "checker": checker}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    chain = [Event(**ev) for ev in data["chain"]]
    assert [e.type for e in chain] == ["CREATED", "VALIDATED", "APPROVED", "LIMIT_CHECKED"]

    registry = load_registry("infra/keys/registry.json")
    assert all(verify_event(e, registry) for e in chain)
