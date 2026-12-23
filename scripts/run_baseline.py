"""Run baseline Binance replay attack against legacy signer and write results/baseline.json.

Owner: SEC-4 (P2-A).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from simulator.attacks.binance_replay import run_replay


def main() -> int:
    parser = argparse.ArgumentParser(description="Run baseline attack (SIGNER_MODE=legacy)")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--rate", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--signer-url", default="http://127.0.0.1:8005")
    parser.add_argument("--out", default="results/baseline.json")
    args = parser.parse_args()

    started_at = datetime.now(UTC).isoformat()
    t0 = time.monotonic()

    with httpx.Client(timeout=5.0) as client:
        before = client.get(f"{args.signer_url}/stats").json()

    records = run_replay(
        duration=args.duration,
        rate=args.rate,
        channels=["swift", "rtgs", "cliq"],
        seed=args.seed,
        target="signer",
        signer_url=args.signer_url,
        out_path=Path("results/attack_legacy.jsonl"),
    )

    with httpx.Client(timeout=5.0) as client:
        after = client.get(f"{args.signer_url}/stats").json()

    ended_at = datetime.now(UTC).isoformat()
    elapsed = time.monotonic() - t0
    loss_delta = Decimal(str(after["loss_jod"])) - Decimal(str(before["loss_jod"]))
    accepted_jod = sum(
        (Decimal(str(r["amount_jod"])) for r in records if r.get("status_code") == 200),
        Decimal(0),
    )
    successful = sum(1 for r in records if r.get("status_code") == 200)

    summary = {
        "loss_jod": float(loss_delta.quantize(Decimal("0.001"))),
        "accepted_jod": float(accepted_jod.quantize(Decimal("0.001"))),
        "total_loss_jod": float(Decimal(str(after["loss_jod"]))),
        "attack_requests": len(records),
        "successful": successful,
        "duration_s": round(elapsed, 2),
        "seed": args.seed,
        "rate": args.rate,
        "started_at": started_at,
        "ended_at": ended_at,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
