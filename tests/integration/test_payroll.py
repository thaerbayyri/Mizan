"""Integration tests for payroll_svc salary_batch workflow. Owner: SEC-2."""

from __future__ import annotations

import json
import os
import subprocess
import uuid

import psycopg
import pytest

from bank.common.contracts import Event

pytestmark = pytest.mark.integration


def _db_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql://flowguard:change-me-local-only@localhost:5432/flowguard",
    )


def test_payroll_creates_salary_batch_events() -> None:
    acc_id = f"acc-pay-{uuid.uuid4().hex[:6]}"
    ben_id = f"ben-pay-{uuid.uuid4().hex[:6]}"
    with psycopg.connect(_db_url()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO accounts (id, kind, daily_limit_jod, balance_jod) "
                "VALUES (%s, 'company', 500000.000, 2000000.000)",
                (acc_id,),
            )
            cur.execute(
                "INSERT INTO beneficiaries (id, iban, first_seen, is_attacker) "
                "VALUES (%s, 'JO12CBJO0010000000000131000302', NOW(), FALSE)",
                (ben_id,),
            )
        conn.commit()

    script = (
        "import json, os, sys, httpx\n"
        "from bank.common.bus import create_redis, read_chain\n"
        "cfg = json.loads(sys.stdin.read())\n"
        "headers = {'X-Bank-Token': os.getenv('BANK_API_TOKEN', '')}\n"
        "with httpx.Client(timeout=10.0) as client:\n"
        "    resp = client.post('http://127.0.0.1:8000/salary-batches', headers=headers, json={\n"
        "        'account_id': cfg['acc_id'], 'beneficiary_id': cfg['ben_id'],\n"
        "        'total_jod': '125000.000', 'employees_count': 42, 'actor_id': 'emp-m-001',\n"
        "    })\n"
        "    assert resp.status_code == 200, resp.text\n"
        "    pid = resp.json()['payment_id']\n"
        "r = create_redis(os.environ['REDIS_URL'])\n"
        "chain = [e.model_dump() for e in read_chain(r, pid)]\n"
        "print(json.dumps({'payment_id': pid, 'chain': chain}))\n"
    )
    proc = subprocess.run(
        ["docker", "compose", "exec", "-T", "payroll_svc", "python", "-c", script],
        input=json.dumps({"acc_id": acc_id, "ben_id": ben_id}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    chain = [Event(**ev) for ev in json.loads(proc.stdout)["chain"]]
    assert [e.type for e in chain] == ["CREATED", "VALIDATED"]
    assert all(e.op_type == "salary_batch" and e.channel == "payroll" for e in chain)
    assert all(e.service_id == "payroll_svc" for e in chain)
