"""Run baseline Binance replay attack against legacy signer and write results/baseline.json.

Owner: SEC-4 (P2-A).
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

from simulator.attacks.binance_replay import run_replay


def main() -> int:
    parser = argparse.ArgumentParser(description="Run baseline attack (SIGNER_MODE=legacy)")
    parser.add_argument("--duration", type=float, default=15.0)
    parser.add_argument("--rate", type=float, default=20.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--signer-url", default="http://localhost:8005")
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
    loss_delta = float(after["loss_jod"]) - float(before["loss_jod"])
    successful = sum(1 for r in records if r.get("status_code") == 200)

    summary = {
        "loss_jod": round(loss_delta, 3),
        "total_loss_jod": float(after["loss_jod"]),
        "attack_requests": len(records),
        "successful": successful,
        "duration_s": round(elapsed, 2),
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
