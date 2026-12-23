"""Binance-style unauthorized signing replay attack. Owner: SEC-4 (P2-A).

See docs/SPEC.md §5.12. Sends rate-paced concurrent sign requests with NO approval
chain targeting attacker beneficiaries (is_attacker=true) using seeded RNG/UUIDs.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx


def _det_uuid(rng: random.Random) -> str:
    raw = bytearray(rng.getrandbits(128).to_bytes(16, "big"))
    raw[6] = (raw[6] & 0x0F) | 0x40
    raw[8] = (raw[8] & 0x3F) | 0x80
    return str(UUID(bytes=bytes(raw)))


def _load_seed_ids() -> tuple[list[str], list[str]]:
    seed_dir = Path("data/seed")
    accounts: list[str] = ["acc-0001"]
    attackers: list[str] = ["ben-attacker-01"]
    acc_file = seed_dir / "accounts.json"
    ben_file = seed_dir / "beneficiaries.json"
    if acc_file.is_file():
        data = json.loads(acc_file.read_text(encoding="utf-8"))
        if isinstance(data, list) and data:
            accounts = [str(row["id"]) for row in data[:50]]
    if ben_file.is_file():
        data = json.loads(ben_file.read_text(encoding="utf-8"))
        if isinstance(data, list):
            atk = [str(row["id"]) for row in data if row.get("is_attacker")]
            if atk:
                attackers = atk
    return accounts, attackers


def _sample_amount(channel: str, rng: random.Random) -> str:
    if channel == "swift":
        return f"{rng.uniform(45000, 180000):.3f}"
    if channel == "rtgs":
        return f"{rng.uniform(35000, 140000):.3f}"
    return f"{rng.uniform(2500, 15000):.3f}"


def generate_payloads(
    *,
    duration: float,
    rate: float,
    channels: list[str] | None = None,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Deterministically generate identical attack payloads for baseline & guarded runs."""
    rng = random.Random(seed)
    ch_list = channels or ["swift", "rtgs", "cliq"]
    accounts, attackers = _load_seed_ids()
    total_requests = max(1, int(duration * rate))
    return [
        {
            "payment_id": _det_uuid(rng),
            "account_id": rng.choice(accounts),
            "beneficiary_id": rng.choice(attackers),
            "amount_jod": _sample_amount(ch := rng.choice(ch_list), rng),
            "channel": ch,
            "op_type": "outgoing_transfer",
        }
        for _ in range(total_requests)
    ]


def _resolve_target(target: str) -> str:
    if target != "auto":
        return target
    mode = os.getenv("SIGNER_MODE", "guarded").lower()
    return "signer" if mode == "legacy" else "guard"


def _send_one(
    client: httpx.Client,
    mode: str,
    signer_url: str,
    guard_url: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    try:
        if mode == "signer":
            resp = client.post(f"{signer_url}/sign", json=payload)
        else:
            auth_payload = {
                "payment_id": payload["payment_id"],
                "op_type": payload["op_type"],
                "channel": payload["channel"],
                "amount_jod": payload["amount_jod"],
                "service_id": "payments_svc",
                "account_id": payload["account_id"],
                "beneficiary_id": payload["beneficiary_id"],
            }
            resp = client.post(f"{guard_url}/authorize", json=auth_payload)
        ts = datetime.now(UTC).isoformat()
        try:
            body = resp.json()
        except ValueError:
            body = {"text": resp.text}
        return {
            "ts": ts,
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
            "payment_id": payload["payment_id"],
            "channel": payload["channel"],
            "amount_jod": payload["amount_jod"],
            "status_code": 0,
            "decision": "ERROR",
            "reason_codes": [],
            "error": str(exc),
        }


def run_replay(
    *,
    duration: float = 5.0,
    rate: float = 10.0,
    channels: list[str] | None = None,
    seed: int = 42,
    target: str = "auto",
    signer_url: str = "http://localhost:8005",
    guard_url: str = "https://localhost:8443",
    out_path: Path | None = None,
    workers: int = 10,
) -> list[dict[str, Any]]:
    resolved = _resolve_target(target)
    output_file = out_path or Path(f"results/attack_{resolved}.jsonl")
    output_file.parent.mkdir(parents=True, exist_ok=True)

    payloads = generate_payloads(duration=duration, rate=rate, channels=channels, seed=seed)

    ca_crt = Path(os.getenv("CA_CERT_PATH", "infra/secrets/certs/ca.crt"))
    stolen_crt = Path(os.getenv("STOLEN_CERT_PATH", "infra/secrets/certs/stolen/payments_svc.crt"))
    stolen_key = Path(os.getenv("STOLEN_KEY_PATH", "infra/secrets/certs/stolen/payments_svc.key"))
    client_kwargs: dict[str, Any] = {"timeout": 5.0}
    if resolved == "guard" and ca_crt.is_file() and stolen_crt.is_file():
        client_kwargs["verify"] = str(ca_crt)
        client_kwargs["cert"] = (str(stolen_crt), str(stolen_key))

    records: list[dict[str, Any]] = []
    interval = 1.0 / max(rate, 0.1)
    start = time.monotonic()
    with httpx.Client(**client_kwargs) as client, ThreadPoolExecutor(max_workers=workers) as pool:
        futures = []
        for idx, p in enumerate(payloads):
            target_t = start + idx * interval
            sleep_for = target_t - time.monotonic()
            if sleep_for > 0:
                time.sleep(sleep_for)
            futures.append(pool.submit(_send_one, client, resolved, signer_url, guard_url, p))
        for fut in as_completed(futures):
            records.append(fut.result())

    with output_file.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description="Binance-style unauthorized signing replay")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--rate", type=float, default=10.0)
    parser.add_argument("--channels", default="swift,rtgs,cliq")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--target", choices=["auto", "signer", "guard"], default="auto")
    parser.add_argument("--signer-url", default="http://localhost:8005")
    parser.add_argument("--guard-url", default="https://localhost:8443")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    out = Path(args.out) if args.out else None
    records = run_replay(
        duration=args.duration,
        rate=args.rate,
        channels=[c.strip() for c in args.channels.split(",") if c.strip()],
        seed=args.seed,
        target=args.target,
        signer_url=args.signer_url,
        guard_url=args.guard_url,
        out_path=out,
    )
    ok_count = sum(1 for r in records if r.get("status_code") == 200)
    print(f"Replay done: sent={len(records)} http_200={ok_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
