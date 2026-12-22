"""Run the same Binance replay attack against the guarded stack and write results/guarded.json.

Owner: SEC-4 (P4-A).
"""

from __future__ import annotations

import argparse
import json
import random
import ssl
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from simulator.attacks.binance_replay import _load_seed_ids, _sample_amount


def _build_mtls_context(ca_crt: Path, client_crt: Path, client_key: Path) -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile=str(ca_crt))
    ctx.load_cert_chain(certfile=str(client_crt), keyfile=str(client_key))
    return ctx


def _send_one_guarded(
    client: httpx.Client,
    guard_url: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    auth_payload = {
        "payment_id": payload["payment_id"],
        "op_type": payload["op_type"],
        "channel": payload["channel"],
        "amount_jod": payload["amount_jod"],
        "service_id": "payments_svc",
    }
    try:
        resp = client.post(f"{guard_url}/authorize", json=auth_payload)
        t_done = time.monotonic()
        ts_done = datetime.now(UTC).isoformat()
        try:
            body = resp.json()
        except ValueError:
            body = {"text": resp.text}
        return {
            "ts": ts_done,
            "t_mono": t_done,
            "payment_id": payload["payment_id"],
            "channel": payload["channel"],
            "amount_jod": payload["amount_jod"],
            "status_code": resp.status_code,
            "decision": body.get("decision") if isinstance(body, dict) else None,
            "reason_codes": body.get("reason_codes") if isinstance(body, dict) else [],
            "response": body,
        }
    except (httpx.HTTPError, OSError, ValueError) as exc:
        return {
            "ts": datetime.now(UTC).isoformat(),
            "t_mono": time.monotonic(),
            "payment_id": payload["payment_id"],
            "channel": payload["channel"],
            "amount_jod": payload["amount_jod"],
            "status_code": 0,
            "decision": "ERROR",
            "reason_codes": [],
            "error": str(exc),
        }


def run_guarded_attack(
    *,
    duration: float = 5.0,
    rate: float = 10.0,
    seed: int = 42,
    signer_url: str = "http://localhost:8005",
    guard_url: str = "https://localhost:8443",
    out_path: Path = Path("results/guarded.json"),
    jsonl_path: Path = Path("results/attack_guarded.jsonl"),
    workers: int = 10,
) -> dict[str, Any]:
    rng = random.Random(seed)
    ch_list = ["swift", "rtgs", "cliq"]
    accounts, attackers = _load_seed_ids()
    total_requests = max(1, int(duration * rate))

    payloads = [
        {
            "payment_id": str(uuid4()),
            "account_id": rng.choice(accounts),
            "beneficiary_id": rng.choice(attackers),
            "amount_jod": _sample_amount(ch := rng.choice(ch_list), rng),
            "channel": ch,
            "op_type": "outgoing_transfer",
        }
        for _ in range(total_requests)
    ]

    ca_crt = Path("infra/secrets/certs/ca.crt")
    stolen_crt = Path("infra/secrets/certs/stolen/payments_svc.crt")
    stolen_key = Path("infra/secrets/certs/stolen/payments_svc.key")
    ssl_ctx = _build_mtls_context(ca_crt, stolen_crt, stolen_key)

    with httpx.Client(timeout=5.0) as signer_client:
        before_resp = signer_client.get(f"{signer_url}/stats")
        before_resp.raise_for_status()
        before = before_resp.json()

    first_malicious_at = datetime.now(UTC).isoformat()
    t0 = time.monotonic()
    records: list[dict[str, Any]] = []
    with (
        httpx.Client(verify=ssl_ctx, timeout=5.0) as client,
        ThreadPoolExecutor(max_workers=workers) as pool,
    ):
        futures = [pool.submit(_send_one_guarded, client, guard_url, p) for p in payloads]
        for fut in as_completed(futures):
            records.append(fut.result())

    elapsed = time.monotonic() - t0
    with httpx.Client(timeout=5.0) as signer_client:
        after_resp = signer_client.get(f"{signer_url}/stats")
        after_resp.raise_for_status()
        after = after_resp.json()

    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            clean = {k: v for k, v in rec.items() if k != "t_mono"}
            fh.write(json.dumps(clean, ensure_ascii=False) + "\n")

    decisions = Counter(str(r.get("decision") or "ERROR") for r in records)
    protected = sum(
        (
            Decimal(str(r["amount_jod"]))
            for r in records
            if r.get("decision") in {"HOLD", "BLOCK", "FREEZE"}
        ),
        Decimal(0),
    )
    loss_delta = float(after["loss_jod"]) - float(before["loss_jod"])

    blocked_recs = [r for r in records if r.get("decision") in {"BLOCK", "FREEZE"}]
    if blocked_recs:
        first_block = min(blocked_recs, key=lambda r: float(r["t_mono"]))
        first_block_at = str(first_block["ts"])
        detection_seconds = max(0.0, float(first_block["t_mono"]) - t0)
    else:
        first_block_at = None
        detection_seconds = None

    summary: dict[str, Any] = {
        "loss_jod": round(loss_delta, 3),
        "protected_jod": round(float(protected), 3),
        "attack_requests": len(records),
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
    parser.add_argument("--signer-url", default="http://localhost:8005")
    parser.add_argument("--guard-url", default="https://localhost:8443")
    parser.add_argument("--out", default="results/guarded.json")
    args = parser.parse_args()

    summary = run_guarded_attack(
        duration=args.duration,
        rate=args.rate,
        seed=args.seed,
        signer_url=args.signer_url,
        guard_url=args.guard_url,
        out_path=Path(args.out),
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
