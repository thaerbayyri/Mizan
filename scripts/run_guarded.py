"""Run the same Binance replay attack against the guarded stack and write results/guarded.json.

Owner: SEC-4 (P4-A).
Executes from inside the ``rogue`` container when available so image attestation
is exercised on-network, falling back to host mTLS only if explicitly requested.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from bank.common.config import _default_database_url
from simulator.attacks.binance_replay import generate_payloads, run_replay


def _query_db_loss_jod() -> Decimal | None:
    db_url = _default_database_url()
    if not db_url:
        return None
    # Replace internal docker host with 127.0.0.1 when running from host CLI.
    host_url = db_url.replace("@postgres:", "@127.0.0.1:")
    try:
        with (
            psycopg.connect(
                host_url, autocommit=True, row_factory=dict_row, connect_timeout=3
            ) as conn,
            conn.cursor() as cur,
        ):
            cur.execute(
                """
                SELECT COALESCE(
                    SUM(CASE WHEN b.is_attacker THEN l.amount_jod ELSE 0 END), 0
                )::numeric(18,3) AS loss_jod
                FROM ledger l
                LEFT JOIN beneficiaries b ON b.id = l.credit_beneficiary
                """
            )
            row = cur.fetchone()
            return Decimal(str(row["loss_jod"])) if row else Decimal(0)
    except Exception:  # noqa: BLE001
        return None


def _run_via_rogue_container(
    payloads: list[dict[str, Any]],
    *,
    rate: float,
    jsonl_path: Path,
) -> list[dict[str, Any]] | None:
    """Execute the attack from inside the ``rogue`` container over bank_net mTLS."""
    check = subprocess.run(
        ["docker", "compose", "--profile", "attack", "ps", "-q", "rogue"],
        capture_output=True,
        text=True,
        check=False,
    )
    if check.returncode != 0 or not check.stdout.strip():
        return None

    interval = 1.0 / max(rate, 0.1)
    script = (
        "import json, sys, time, urllib.request, ssl\n"
        "from datetime import UTC, datetime\n"
        "payloads = json.loads(sys.stdin.read())\n"
        "ctx = ssl.create_default_context(cafile='/run/secrets/ca.crt')\n"
        "ctx.load_cert_chain('/run/secrets/stolen/payments_svc.crt', '/run/secrets/stolen/payments_svc.key')\n"
        f"interval = {interval:.6f}\n"
        "t0 = time.monotonic()\n"
        "out = []\n"
        "for i, p in enumerate(payloads):\n"
        "    sl = (t0 + i * interval) - time.monotonic()\n"
        "    if sl > 0: time.sleep(sl)\n"
        "    body = json.dumps({'payment_id': p['payment_id'], 'op_type': p['op_type'], 'channel': p['channel'], 'amount_jod': p['amount_jod'], 'service_id': 'payments_svc', 'account_id': p['account_id'], 'beneficiary_id': p['beneficiary_id']}).encode()\n"
        "    req = urllib.request.Request('https://guard_nginx:8443/authorize', data=body, headers={'Content-Type': 'application/json'})\n"
        "    try:\n"
        "        with urllib.request.urlopen(req, context=ctx, timeout=5) as resp:\n"
        "            raw = json.loads(resp.read().decode())\n"
        "            out.append({'ts': datetime.now(UTC).isoformat(), 'payment_id': p['payment_id'], 'channel': p['channel'], 'amount_jod': p['amount_jod'], 'status_code': resp.status, 'decision': raw.get('decision'), 'reason_codes': raw.get('reason_codes', []), 'response': raw})\n"
        "    except Exception as exc:\n"
        "        out.append({'ts': datetime.now(UTC).isoformat(), 'payment_id': p['payment_id'], 'channel': p['channel'], 'amount_jod': p['amount_jod'], 'status_code': 0, 'decision': 'ERROR', 'reason_codes': [], 'error': str(exc)})\n"
        "print(json.dumps(out))\n"
    )
    proc = subprocess.run(
        [
            "docker",
            "compose",
            "--profile",
            "attack",
            "exec",
            "-T",
            "rogue",
            "python3",
            "-c",
            script,
        ],
        input=json.dumps(payloads),
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    records = json.loads(proc.stdout)
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return records


def run_guarded_attack(
    *,
    duration: float = 5.0,
    rate: float = 10.0,
    seed: int = 42,
    guard_url: str = "https://127.0.0.1:8443",
    out_path: Path = Path("results/guarded.json"),
    jsonl_path: Path = Path("results/attack_guarded.jsonl"),
    use_rogue: bool = True,
) -> dict[str, Any]:
    payloads = generate_payloads(duration=duration, rate=rate, seed=seed)
    loss_before = _query_db_loss_jod()

    first_malicious_dt = datetime.now(UTC)
    first_malicious_at = first_malicious_dt.isoformat()
    t0 = time.monotonic()

    source = "rogue_container"
    records = (
        _run_via_rogue_container(payloads, rate=rate, jsonl_path=jsonl_path) if use_rogue else None
    )
    if records is None:
        source = "host_mtls"
        records = run_replay(
            duration=duration,
            rate=rate,
            channels=["swift", "rtgs", "cliq"],
            seed=seed,
            target="guard",
            guard_url=guard_url,
            out_path=jsonl_path,
        )

    elapsed = time.monotonic() - t0
    loss_after = _query_db_loss_jod()
    loss_delta = (
        (loss_after - loss_before)
        if (loss_before is not None and loss_after is not None)
        else Decimal(0)
    )

    decisions = Counter(str(r.get("decision") or "ERROR") for r in records)
    protected = sum(
        (
            Decimal(str(r["amount_jod"]))
            for r in records
            if r.get("decision") in {"HOLD", "BLOCK", "FREEZE"}
        ),
        Decimal(0),
    )

    blocked_recs = [r for r in records if r.get("decision") in {"BLOCK", "FREEZE"}]
    if blocked_recs:
        first_block = min(blocked_recs, key=lambda r: str(r["ts"]))
        first_block_at = str(first_block["ts"])
        first_block_dt = datetime.fromisoformat(first_block_at)
        detection_seconds = max(0.0, (first_block_dt - first_malicious_dt).total_seconds())
    else:
        first_block_at = None
        detection_seconds = None

    summary: dict[str, Any] = {
        "loss_jod": float(loss_delta.quantize(Decimal("0.001"))),
        "protected_jod": float(protected.quantize(Decimal("0.001"))),
        "attack_requests": len(records),
        "source": source,
        "seed": seed,
        "rate": rate,
        "first_malicious_at": first_malicious_at,
        "first_block_or_freeze_at": first_block_at,
        "detection_seconds": round(detection_seconds, 4) if detection_seconds is not None else None,
        "duration_s": round(elapsed, 2),
        "decisions_by_type": dict(decisions),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run guarded attack (SIGNER_MODE=guarded)")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--rate", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--guard-url", default=os.getenv("GUARD_URL", "https://127.0.0.1:8443"))
    parser.add_argument(
        "--no-rogue", action="store_true", help="Run from host mTLS instead of rogue container"
    )
    parser.add_argument("--out", default="results/guarded.json")
    args = parser.parse_args()

    summary = run_guarded_attack(
        duration=args.duration,
        rate=args.rate,
        seed=args.seed,
        guard_url=args.guard_url,
        out_path=Path(args.out),
        use_rogue=not args.no_rogue,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
