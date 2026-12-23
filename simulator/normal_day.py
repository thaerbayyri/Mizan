"""Live normal-day traffic generator against running mock bank services. Owner: AI-1.

Usage:
    python simulator/normal_day.py --rate 10 --duration 600 --seed 42
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import httpx
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from simulator.distributions import (
    CHANNEL_AMOUNT_PARAMS,
    CHANNEL_PROBS,
    CHANNELS,
    DUAL_APPROVAL_OUTGOING_JOD,
)


def _load_seed_choices(seed_dir: Path) -> tuple[list[str], list[str], list[str], dict]:
    accounts = [a["id"] for a in json.loads((seed_dir / "accounts.json").read_text("utf-8"))]
    bens = [
        b["id"]
        for b in json.loads((seed_dir / "beneficiaries.json").read_text("utf-8"))
        if not b.get("is_attacker")
    ]
    employees = json.loads((seed_dir / "employees.json").read_text("utf-8"))
    makers = [e["id"] for e in employees if e["role"] == "maker"]
    pairs = json.loads((seed_dir / "maker_checker_pairs.json").read_text("utf-8"))
    return accounts, bens, makers, pairs


async def _send_one_payment(
    client: httpx.AsyncClient,
    *,
    payments_url: str,
    approvals_url: str,
    limits_url: str,
    account_id: str,
    beneficiary_id: str,
    amount_jod: str,
    channel: str,
    maker: str,
    checkers: list[str],
) -> bool:
    try:
        r = await client.post(
            f"{payments_url}/payments",
            json={
                "account_id": account_id,
                "beneficiary_id": beneficiary_id,
                "amount_jod": amount_jod,
                "channel": channel,
                "actor_id": maker,
            },
        )
        if r.status_code >= 400:
            return False
        payment_id = r.json()["payment_id"]
        for chk in checkers:
            ra = await client.post(
                f"{approvals_url}/payments/{payment_id}/approve",
                json={"actor_id": chk},
            )
            if ra.status_code >= 400:
                return False
        rl = await client.post(f"{limits_url}/payments/{payment_id}/check-limits")
        if rl.status_code >= 400:
            return False
        rs = await client.post(f"{payments_url}/payments/{payment_id}/submit")
        return rs.status_code < 400
    except httpx.HTTPError:
        return False


async def run_live(
    *,
    rate: float,
    duration: int,
    seed: int,
    concurrency: int,
    payments_url: str,
    approvals_url: str,
    limits_url: str,
    seed_dir: Path,
) -> None:
    accounts, bens, makers, pairs = _load_seed_choices(seed_dir)
    rng = np.random.default_rng(seed)
    sem = asyncio.Semaphore(concurrency)
    stats = {"ok": 0, "err": 0}

    async def worker() -> None:
        async with sem:
            ch = str(rng.choice(CHANNELS, p=CHANNEL_PROBS))
            mu, sigma, cap = CHANNEL_AMOUNT_PARAMS[ch]
            amount = float(np.clip(rng.lognormal(mu, sigma), 1.0, cap))
            maker = makers[int(rng.integers(0, len(makers)))]
            pair = pairs[maker]
            checkers = pair[:2] if amount > DUAL_APPROVAL_OUTGOING_JOD else [pair[0]]
            ok = await _send_one_payment(
                client,
                payments_url=payments_url,
                approvals_url=approvals_url,
                limits_url=limits_url,
                account_id=accounts[int(rng.integers(0, len(accounts)))],
                beneficiary_id=bens[int(rng.integers(0, len(bens)))],
                amount_jod=f"{amount:.3f}",
                channel=ch,
                maker=maker,
                checkers=checkers,
            )
            if ok:
                stats["ok"] += 1
            else:
                stats["err"] += 1

    start = time.monotonic()
    last_report = start
    interval = 1.0 / max(rate, 0.1)
    tasks: set[asyncio.Task[None]] = set()

    async with httpx.AsyncClient(timeout=10.0) as client:
        while time.monotonic() - start < duration:
            t = asyncio.create_task(worker())
            tasks.add(t)
            t.add_done_callback(tasks.discard)
            now = time.monotonic()
            if now - last_report >= 10.0:
                print(
                    f"[{now - start:5.1f}s] ok={stats['ok']} err={stats['err']} "
                    f"inflight={len(tasks)}"
                )
                last_report = now
            await asyncio.sleep(interval)
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    print(f"Finished: ok={stats['ok']} err={stats['err']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Send live normal-day traffic to mock bank.")
    parser.add_argument("--rate", type=float, default=10.0)
    parser.add_argument("--duration", type=int, default=600)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--concurrency", type=int, default=16)
    parser.add_argument(
        "--payments-url", default=os.getenv("PAYMENTS_URL", "http://localhost:8001")
    )
    parser.add_argument(
        "--approvals-url", default=os.getenv("APPROVALS_URL", "http://localhost:8002")
    )
    parser.add_argument("--limits-url", default=os.getenv("LIMITS_URL", "http://localhost:8003"))
    parser.add_argument("--seed-dir", type=Path, default=REPO_ROOT / "data" / "seed")
    args = parser.parse_args()

    asyncio.run(
        run_live(
            rate=args.rate,
            duration=args.duration,
            seed=args.seed,
            concurrency=args.concurrency,
            payments_url=args.payments_url,
            approvals_url=args.approvals_url,
            limits_url=args.limits_url,
            seed_dir=args.seed_dir,
        )
    )


if __name__ == "__main__":
    main()
