"""Deterministic attack scenario generators for Scenarios 6 and 9. Owner: AI-1 (P3-E).

- Scenario 6 (smurfing): many structured payments just below dual-approval threshold
  within a single 60 s window across multiple beneficiaries.
- Scenario 9 (collusion): valid approval chain using a never-seen maker/checker pair
  at 02:30 Asia/Amman to a brand-new beneficiary.
"""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID


def _det_uuid(rng: random.Random) -> str:
    raw = bytearray(rng.getrandbits(128).to_bytes(16, "big"))
    raw[6] = (raw[6] & 0x0F) | 0x40
    raw[8] = (raw[8] & 0x3F) | 0x80
    return str(UUID(bytes=bytes(raw)))


def _fmt_ts(dt: datetime) -> str:
    return f"{dt.strftime('%Y-%m-%dT%H:%M:%S')}.{dt.microsecond // 1000:03d}Z"


def generate_smurfing_burst(
    *,
    count: int = 12,
    channel: str = "swift",
    base_time: datetime | None = None,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Generate *count* structured CREATED events inside one 60 s window."""
    rng = random.Random(seed)
    start = base_time or datetime(2026, 11, 22, 8, 0, 0, tzinfo=UTC)
    events: list[dict[str, Any]] = []
    for i in range(count):
        # Structured amounts just below 50,000 JOD dual-approval cap.
        amt = rng.uniform(47_000.0, 49_900.0)
        ts = start + timedelta(seconds=i * (50.0 / max(1, count)))
        events.append(
            {
                "event_id": _det_uuid(rng),
                "payment_id": _det_uuid(rng),
                "type": "CREATED",
                "service_id": "payments_svc",
                "actor_id": f"emp-smurf-{i % 3}",
                "op_type": "outgoing_transfer",
                "channel": channel,
                "amount_jod": f"{amt:.3f}",
                "beneficiary_id": f"ben-smurf-{i:04d}",
                "account_id": "acc-smurf-01",
                "ts": _fmt_ts(ts),
                "payload": {"scenario": 6},
                "sig": "",
            }
        )
    return events


def generate_collusion_chains(
    *,
    count: int = 20,
    seed: int = 42,
) -> list[list[dict[str, Any]]]:
    """Generate *count* valid-order collusion chains at 02:30 Asia/Amman (23:30 UTC)."""
    rng = random.Random(seed)
    base = datetime(2026, 11, 18, 23, 30, 0, tzinfo=UTC)
    chains: list[list[dict[str, Any]]] = []
    for i in range(count):
        pid = _det_uuid(rng)
        maker = f"emp-collude-m-{i:03d}"
        checker = f"emp-collude-c-{i:03d}"
        ben = f"ben-attacker-collude-{i:04d}"
        amt = f"{rng.uniform(30_000.0, 85_000.0):.3f}"
        t0 = base + timedelta(seconds=i * 30)
        steps = [
            ("CREATED", "payments_svc", maker, 0),
            ("VALIDATED", "payments_svc", "payments_svc", 5),
            ("APPROVED", "approvals_svc", checker, 15),
            ("LIMIT_CHECKED", "limits_svc", "limits_svc", 25),
        ]
        chains.append(
            [
                {
                    "event_id": _det_uuid(rng),
                    "payment_id": pid,
                    "type": ev_type,
                    "service_id": svc,
                    "actor_id": actor,
                    "op_type": "outgoing_transfer",
                    "channel": "swift",
                    "amount_jod": amt,
                    "beneficiary_id": ben,
                    "account_id": "acc-collude-01",
                    "ts": _fmt_ts(t0 + timedelta(seconds=offset)),
                    "payload": {"scenario": 9},
                    "sig": "",
                }
                for ev_type, svc, actor, offset in steps
            ]
        )
    return chains
