"""Generate hand-designed sample event chains for early AI development. Owner: AI-2.

See P0-G and docs/CONTRACTS.md.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from simulator.common import AMMAN_TZ, format_jod, format_utc_ts, make_rng

DEFAULT_OUT = Path(__file__).resolve().parent / "sample_events.json"

NORMAL_OUTGOING_COUNT = 170
NORMAL_SALARY_COUNT = 20
COLLUSION_COUNT = 5
SMURFING_COUNT = 5

DUAL_APPROVAL_OUTGOING = Decimal("50000.000")
DUAL_APPROVAL_SALARY = Decimal("200000.000")

# Sunday 2026-11-22 in Asia/Amman (working day).
BASE_DAY_AMMAN = datetime(2026, 11, 22, 8, 0, 0, tzinfo=AMMAN_TZ)


def _det_uuid(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def _event(
    rng: random.Random,
    *,
    payment_id: str,
    event_type: str,
    service_id: str,
    actor_id: str,
    op_type: str,
    channel: str,
    amount_jod: str,
    beneficiary_id: str,
    account_id: str,
    ts: datetime,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "event_id": _det_uuid(rng),
        "payment_id": payment_id,
        "type": event_type,
        "service_id": service_id,
        "actor_id": actor_id,
        "op_type": op_type,
        "channel": channel,
        "amount_jod": amount_jod,
        "beneficiary_id": beneficiary_id,
        "account_id": account_id,
        "ts": format_utc_ts(ts),
        "payload": payload or {},
        "sig": "unsigned",
    }


def _build_chain(
    rng: random.Random,
    *,
    payment_id: str,
    op_type: str,
    channel: str,
    amount: Decimal,
    account_id: str,
    beneficiary_id: str,
    maker: str,
    checkers: list[str],
    start_ts: datetime,
    tight_timing: bool = False,
) -> list[dict[str, Any]]:
    initiator = "payments_svc" if op_type == "outgoing_transfer" else "payroll_svc"
    amount_str = format_jod(amount)
    t = start_ts.astimezone(UTC)

    events: list[dict[str, Any]] = [
        _event(
            rng,
            payment_id=payment_id,
            event_type="CREATED",
            service_id=initiator,
            actor_id=maker,
            op_type=op_type,
            channel=channel,
            amount_jod=amount_str,
            beneficiary_id=beneficiary_id,
            account_id=account_id,
            ts=t,
        )
    ]
    t += timedelta(seconds=rng.randint(2, 5) if tight_timing else rng.randint(5, 30))
    events.append(
        _event(
            rng,
            payment_id=payment_id,
            event_type="VALIDATED",
            service_id=initiator,
            actor_id=initiator,
            op_type=op_type,
            channel=channel,
            amount_jod=amount_str,
            beneficiary_id=beneficiary_id,
            account_id=account_id,
            ts=t,
        )
    )
    for checker in checkers:
        t += timedelta(seconds=rng.randint(3, 8) if tight_timing else rng.randint(60, 600))
        events.append(
            _event(
                rng,
                payment_id=payment_id,
                event_type="APPROVED",
                service_id="approvals_svc",
                actor_id=checker,
                op_type=op_type,
                channel=channel,
                amount_jod=amount_str,
                beneficiary_id=beneficiary_id,
                account_id=account_id,
                ts=t,
            )
        )
    t += timedelta(seconds=rng.randint(2, 6) if tight_timing else rng.randint(15, 120))
    events.append(
        _event(
            rng,
            payment_id=payment_id,
            event_type="LIMIT_CHECKED",
            service_id="limits_svc",
            actor_id="limits_svc",
            op_type=op_type,
            channel=channel,
            amount_jod=amount_str,
            beneficiary_id=beneficiary_id,
            account_id=account_id,
            ts=t,
        )
    )
    t += timedelta(seconds=rng.randint(1, 3) if tight_timing else rng.randint(5, 30))
    events.append(
        _event(
            rng,
            payment_id=payment_id,
            event_type="SIGN_REQUESTED",
            service_id="guard",
            actor_id="guard",
            op_type=op_type,
            channel=channel,
            amount_jod=amount_str,
            beneficiary_id=beneficiary_id,
            account_id=account_id,
            ts=t,
        )
    )
    t += timedelta(seconds=rng.randint(1, 2) if tight_timing else rng.randint(1, 5))
    events.append(
        _event(
            rng,
            payment_id=payment_id,
            event_type="SIGNED",
            service_id="signer_gateway",
            actor_id="signer_gateway",
            op_type=op_type,
            channel=channel,
            amount_jod=amount_str,
            beneficiary_id=beneficiary_id,
            account_id=account_id,
            ts=t,
        )
    )
    t += timedelta(seconds=rng.randint(1, 2) if tight_timing else rng.randint(1, 5))
    events.append(
        _event(
            rng,
            payment_id=payment_id,
            event_type="SETTLED",
            service_id="signer_gateway",
            actor_id="signer_gateway",
            op_type=op_type,
            channel=channel,
            amount_jod=amount_str,
            beneficiary_id=beneficiary_id,
            account_id=account_id,
            ts=t,
        )
    )
    return events


def _sample_amount(rng: random.Random, channel: str) -> Decimal:
    if channel == "cliq":
        val = rng.uniform(15.0, 2_500.0)
    elif channel == "rtgs":
        val = rng.uniform(2_000.0, 80_000.0)
    elif channel == "swift":
        val = rng.uniform(10_000.0, 150_000.0)
    else:  # payroll
        val = rng.uniform(25_000.0, 300_000.0)
    return Decimal(f"{val:.3f}")


def build_samples(seed: int = 42) -> dict[str, Any]:
    """Build deterministic ~200-payment sample dataset (190 normal + 10 anomalies)."""
    rng = make_rng(seed)
    makers = [f"emp-m-{i:03d}" for i in range(1, 11)]
    checkers = [f"emp-c-{i:03d}" for i in range(1, 11)]
    usual_pairs: dict[str, list[str]] = {
        maker: [checkers[idx % len(checkers)], checkers[(idx + 1) % len(checkers)]]
        for idx, maker in enumerate(makers)
    }

    payments: list[dict[str, Any]] = []
    # 170 normal outgoing_transfer payments in business hours
    for idx in range(NORMAL_OUTGOING_COUNT):
        channel = rng.choices(["cliq", "rtgs", "swift"], weights=[70, 20, 10], k=1)[0]
        amount = _sample_amount(rng, channel)
        maker = makers[idx % len(makers)]
        pair = usual_pairs[maker]
        if amount > DUAL_APPROVAL_OUTGOING:
            chosen_checkers = pair[:2]
        else:
            chosen_checkers = [rng.choice(pair)]
        day_offset = idx % 5  # Sun..Thu
        minute_offset = rng.randint(0, 6 * 60)  # 08:00..14:00 Amman (chain completes < 16:00)
        start_ts = BASE_DAY_AMMAN + timedelta(days=day_offset, minutes=minute_offset)
        payment_id = _det_uuid(rng)
        events = _build_chain(
            rng,
            payment_id=payment_id,
            op_type="outgoing_transfer",
            channel=channel,
            amount=amount,
            account_id=f"acc-{(idx % 200) + 1:05d}",
            beneficiary_id=f"ben-{(idx % 500) + 1:05d}",
            maker=maker,
            checkers=chosen_checkers,
            start_ts=start_ts,
        )
        payments.append({"payment_id": payment_id, "label": "normal", "events": events})

    # 20 normal salary_batch payments from payroll_svc
    for idx in range(NORMAL_SALARY_COUNT):
        amount = _sample_amount(rng, "payroll")
        maker = makers[idx % len(makers)]
        pair = usual_pairs[maker]
        chosen_checkers = pair[:2] if amount > DUAL_APPROVAL_SALARY else [pair[0]]
        start_ts = BASE_DAY_AMMAN + timedelta(days=4, hours=2, minutes=idx * 2)
        payment_id = _det_uuid(rng)
        events = _build_chain(
            rng,
            payment_id=payment_id,
            op_type="salary_batch",
            channel="payroll",
            amount=amount,
            account_id=f"acc-{1401 + idx:05d}",
            beneficiary_id=f"ben-{600 + idx:05d}",
            maker=maker,
            checkers=chosen_checkers,
            start_ts=start_ts,
        )
        payments.append({"payment_id": payment_id, "label": "normal", "events": events})

    anomalies: list[dict[str, Any]] = []
    # 5 collusion-style anomalies: unseen maker/checker pair, 02:30 Amman, new beneficiaries
    for idx in range(COLLUSION_COUNT):
        maker = makers[0]
        unseen_checker = checkers[5 + (idx % 5)]
        start_ts = datetime(2026, 11, 23, 2, 30, idx * 10, tzinfo=AMMAN_TZ)
        payment_id = _det_uuid(rng)
        amount = Decimal("48500.000")
        events = _build_chain(
            rng,
            payment_id=payment_id,
            op_type="outgoing_transfer",
            channel="swift",
            amount=amount,
            account_id=f"acc-{1500 + idx:05d}",
            beneficiary_id=f"ben-new-{idx + 1:03d}",
            maker=maker,
            checkers=[unseen_checker],
            start_ts=start_ts,
        )
        anomalies.append({"payment_id": payment_id, "label": "collusion", "events": events})

    # 5 smurfing anomalies: burst of small payments from distinct accounts within 3 minutes
    burst_start = BASE_DAY_AMMAN + timedelta(hours=3)
    for idx in range(SMURFING_COUNT):
        maker = makers[idx % len(makers)]
        checker = usual_pairs[maker][0]
        start_ts = burst_start + timedelta(seconds=idx * 25)
        payment_id = _det_uuid(rng)
        amount = Decimal(f"{rng.randint(850, 1450)}.000")
        events = _build_chain(
            rng,
            payment_id=payment_id,
            op_type="outgoing_transfer",
            channel="cliq",
            amount=amount,
            account_id=f"acc-{1800 + idx:05d}",
            beneficiary_id="ben-atk-001",
            maker=maker,
            checkers=[checker],
            start_ts=start_ts,
            tight_timing=True,
        )
        anomalies.append({"payment_id": payment_id, "label": "smurfing", "events": events})

    return {
        "seed": seed,
        "maker_checker_pairs": usual_pairs,
        "payments": payments,
        "anomalies": anomalies,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate hand-designed sample event fixtures.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    data = build_samples(seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        f"Wrote {len(data['payments'])} normal payments and "
        f"{len(data['anomalies'])} anomalies to {args.out}"
    )


if __name__ == "__main__":
    main()
