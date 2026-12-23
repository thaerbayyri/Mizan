"""Attacker console HTTP helpers for the untrusted rogue container. Owner: SEC-4 / AI-1."""

from __future__ import annotations

import os
import random
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

import httpx

from dashboard.components.helpers import parse_amount_jod


def _rogue_base_url() -> str:
    return os.getenv("ROGUE_URL", "http://rogue:8000").rstrip("/")


def fetch_rogue_health() -> dict[str, Any]:
    """Check whether the untrusted ``rogue`` attacker container is reachable."""
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{_rogue_base_url()}/health")
            if resp.status_code == 200:
                data = resp.json()
                return {"online": True, "detail": data.get("service", "rogue")}
    except (httpx.HTTPError, ValueError):
        return {"online": False, "detail": "unreachable"}
    return {"online": False, "detail": "unhealthy"}


def launch_rogue_attack(
    *,
    target: str = "guard",
    count: int = 1,
    channel: str = "swift",
    amount_jod: str = "75000.000",
    seed: int = 42,
    op_type: str = "outgoing_transfer",
    replay_payment_id: str | None = None,
) -> list[dict[str, Any]]:
    """Dispatch unauthorized signing attempts via the ``rogue`` container."""
    parsed_amt = parse_amount_jod(amount_jod)
    if parsed_amt is None:
        return [
            {
                "ts": datetime.now(UTC).strftime("%H:%M:%S.%f")[:-3],
                "payment_id": "invalid",
                "target": target,
                "channel": channel,
                "amount_jod": "0.000",
                "http_status": 0,
                "decision": "ERROR",
                "reason": "Invalid amount_jod: must be >= 0.001 JOD",
            }
        ]
    normalized_amt = f"{parsed_amt.quantize(Decimal('0.001')):.3f}"
    capped_count = max(1, min(int(count), 20))
    rng = random.Random(seed)
    results: list[dict[str, Any]] = []
    attack_url = f"{_rogue_base_url()}/attack"

    with httpx.Client(timeout=5.0) as client:
        for _ in range(capped_count):
            pid = replay_payment_id or str(uuid4())
            acct = f"acc-{rng.randint(1, 50):04d}"
            ben = f"ben-attacker-{rng.randint(1, 20):02d}"
            payload: dict[str, Any] = {
                "payment_id": pid,
                "op_type": op_type,
                "channel": channel,
                "amount_jod": normalized_amt,
                "service_id": "payments_svc",
                "account_id": acct,
                "beneficiary_id": ben,
            }
            ts = datetime.now(UTC).strftime("%H:%M:%S.%f")[:-3]
            try:
                resp = client.post(attack_url, json={"target": target, "payload": payload})
                if resp.status_code == 200:
                    data = resp.json()
                    up_status = int(data.get("upstream_status", 0))
                    body = data.get("response") or {}
                    if isinstance(body, dict) and body.get("decision"):
                        decision = str(body["decision"])
                        reasons = [
                            str(r)
                            for r in (body.get("reasons_en") or body.get("reason_codes") or [])
                        ]
                    elif up_status == 200 and target == "signer":
                        decision = "SIGNED"
                        reasons = ["Accepted without approval chain"]
                    elif up_status == 200:
                        decision = "ERROR"
                        reasons = ["Unexpected 200 response without guard decision"]
                    else:
                        decision = "REJECTED"
                        detail = body.get("detail") if isinstance(body, dict) else str(body)
                        reasons = [str(detail or f"HTTP {up_status}")]
                else:
                    up_status = resp.status_code
                    decision = "ERROR"
                    reasons = [resp.text[:120]]
            except (httpx.HTTPError, OSError, ValueError) as exc:
                up_status = 0
                decision = "ERROR"
                reasons = [str(exc)[:120]]

            results.append(
                {
                    "ts": ts,
                    "payment_id": pid,
                    "target": target,
                    "channel": channel,
                    "amount_jod": normalized_amt,
                    "http_status": up_status,
                    "decision": decision,
                    "reason": "; ".join(reasons) if reasons else "—",
                }
            )
    return results
