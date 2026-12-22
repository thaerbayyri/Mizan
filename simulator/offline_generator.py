"""Vectorized 14-day synthetic bank event generator. Owner: AI-1.

Writes data/sim/day_01.parquet .. day_XX.parquet and data/sim/meta.json per docs/CONTRACTS.md §2.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from simulator.common import AMMAN_TZ
from simulator.distributions import (
    APPROVED_MAX_S,
    APPROVED_MIN_S,
    BUSINESS_DAY_MAX_PAYMENTS,
    BUSINESS_DAY_MIN_PAYMENTS,
    CHANNEL_AMOUNT_PARAMS,
    CHANNEL_PROBS,
    CHANNELS,
    DUAL_APPROVAL_OUTGOING_JOD,
    DUAL_APPROVAL_SALARY_JOD,
    HOURLY_WEIGHTS,
    LIMIT_CHECKED_MAX_S,
    LIMIT_CHECKED_MIN_S,
    NEW_BENEFICIARY_PROB,
    PAYROLL_BATCH_COUNT,
    PAYROLL_HOUR_AMMAN,
    SETTLED_MAX_MS,
    SIGN_REQUESTED_MAX_S,
    SIGN_REQUESTED_MIN_S,
    SIGNED_MAX_MS,
    USUAL_CHECKER_PROB,
    VALIDATED_MAX_S,
    VALIDATED_MIN_S,
    WEEKEND_VOLUME_FACTOR,
)

# Exact schema per docs/CONTRACTS.md §2 (all event fields except sig, plus is_attack).
EVENT_PARQUET_SCHEMA = pa.schema(
    [
        ("event_id", pa.string()),
        ("payment_id", pa.string()),
        ("type", pa.string()),
        ("service_id", pa.string()),
        ("actor_id", pa.string()),
        ("op_type", pa.string()),
        ("channel", pa.string()),
        ("amount_jod", pa.string()),
        ("beneficiary_id", pa.string()),
        ("account_id", pa.string()),
        ("ts", pa.timestamp("ns", tz="UTC")),
        ("payload", pa.string()),
        ("is_attack", pa.bool_()),
    ]
)

BUSINESS_WEEKDAYS = frozenset({6, 0, 1, 2, 3})  # Sun..Thu


def _load_seed_data(seed_dir: Path) -> tuple[list[str], list[str], list[dict[str, str]], dict]:
    accounts = json.loads((seed_dir / "accounts.json").read_text(encoding="utf-8"))
    beneficiaries = json.loads((seed_dir / "beneficiaries.json").read_text(encoding="utf-8"))
    employees = json.loads((seed_dir / "employees.json").read_text(encoding="utf-8"))
    pairs = json.loads((seed_dir / "maker_checker_pairs.json").read_text(encoding="utf-8"))

    account_ids = [a["id"] for a in accounts]
    normal_bens = [b["id"] for b in beneficiaries if not b.get("is_attacker")]
    return account_ids, normal_bens, employees, pairs


def _last_business_day_in_window(days: list[date]) -> date | None:
    """Return the last Sun–Thu date in the window (used for month-end payroll burst)."""
    business = [d for d in days if d.weekday() in BUSINESS_WEEKDAYS]
    return business[-1] if business else None


def _det_uuids(rng: np.random.Generator, count: int) -> list[str]:
    """Generate *count* deterministic UUID4-formatted strings quickly using numpy."""
    raw = rng.bytes(count * 16)
    buf = bytearray(raw)
    out: list[str] = []
    for i in range(count):
        off = i * 16
        # Set version 4 and RFC 4122 variant bits.
        buf[off + 6] = (buf[off + 6] & 0x0F) | 0x40
        buf[off + 8] = (buf[off + 8] & 0x3F) | 0x80
        out.append(str(uuid.UUID(bytes=bytes(buf[off : off + 16]))))
    return out


def _sample_day_timestamps_ms(
    rng: np.random.Generator,
    day: date,
    n_payments: int,
) -> np.ndarray:
    """Sample CREATED timestamps in epoch milliseconds using NHPP hourly weights."""
    weights = np.array(HOURLY_WEIGHTS, dtype=np.float64)
    probs = weights / weights.sum()
    hours = rng.choice(24, size=n_payments, p=probs)
    offsets_s = rng.integers(0, 3600, size=n_payments)
    offsets_ms = rng.integers(0, 1000, size=n_payments)

    day_start_amman = datetime(day.year, day.month, day.day, 0, 0, 0, tzinfo=AMMAN_TZ)
    base_ms = int(day_start_amman.astimezone(UTC).timestamp() * 1000)
    return base_ms + (hours * 3_600_000) + (offsets_s * 1_000) + offsets_ms


def _sample_amounts(rng: np.random.Generator, channels: np.ndarray) -> np.ndarray:
    """Vectorized log-normal amount sampling capped per channel, rounded to fils."""
    amounts = np.empty(len(channels), dtype=np.float64)
    for ch in (*CHANNELS, "payroll"):
        mask = channels == ch
        count = int(mask.sum())
        if count == 0:
            continue
        mu, sigma, cap = CHANNEL_AMOUNT_PARAMS[ch]
        vals = rng.lognormal(mean=mu, sigma=sigma, size=count)
        vals = np.clip(vals, 1.0, cap)
        amounts[mask] = np.round(vals, 3)
    return amounts


def _build_day_table(
    *,
    day_index: int,
    day: date,
    seed: int,
    account_ids: list[str],
    beneficiary_ids: list[str],
    makers: list[str],
    checkers: list[str],
    usual_pairs: dict[str, list[str]],
    is_payroll_day: bool,
) -> tuple[pa.Table, int]:
    """Generate a single day's PyArrow table of events and payment count."""
    rng = np.random.default_rng(seed + day_index * 10_007)
    is_biz = day.weekday() in BUSINESS_WEEKDAYS
    base_n = int(rng.integers(BUSINESS_DAY_MIN_PAYMENTS, BUSINESS_DAY_MAX_PAYMENTS + 1))
    n_outgoing = base_n if is_biz else max(1, round(base_n * WEEKEND_VOLUME_FACTOR))
    n_payroll = PAYROLL_BATCH_COUNT if is_payroll_day else 0
    n_total = n_outgoing + n_payroll

    acc_arr = np.array(account_ids, dtype=object)
    ben_arr = np.array(beneficiary_ids, dtype=object)
    maker_arr = np.array(makers, dtype=object)
    checker_arr = np.array(checkers, dtype=object)

    out_channels = rng.choice(CHANNELS, size=n_outgoing, p=CHANNEL_PROBS)
    out_ts_ms = _sample_day_timestamps_ms(rng, day, n_outgoing)
    out_ops = np.full(n_outgoing, "outgoing_transfer", dtype=object)
    out_init_svc = np.full(n_outgoing, "payments_svc", dtype=object)

    if n_payroll > 0:
        pay_start = datetime(
            day.year, day.month, day.day, PAYROLL_HOUR_AMMAN, 0, 0, tzinfo=AMMAN_TZ
        )
        pay_base_ms = int(pay_start.astimezone(UTC).timestamp() * 1000)
        pay_ts_ms = pay_base_ms + rng.integers(0, 3_600_000, size=n_payroll)
        channels = np.concatenate([out_channels, np.full(n_payroll, "payroll", dtype=object)])
        ts_created = np.concatenate([out_ts_ms, pay_ts_ms])
        op_types = np.concatenate([out_ops, np.full(n_payroll, "salary_batch", dtype=object)])
        init_svcs = np.concatenate([out_init_svc, np.full(n_payroll, "payroll_svc", dtype=object)])
    else:
        channels = out_channels
        ts_created = out_ts_ms
        op_types = out_ops
        init_svcs = out_init_svc

    # Sort payments chronologically by CREATED timestamp.
    order = np.argsort(ts_created, kind="stable")
    channels = channels[order]
    ts_created = ts_created[order]
    op_types = op_types[order]
    init_svcs = init_svcs[order]

    amounts = _sample_amounts(rng, channels)
    amount_strs = [f"{a:.3f}" for a in amounts]
    payment_ids = _det_uuids(rng, n_total)
    chosen_accounts = acc_arr[rng.integers(0, len(acc_arr), size=n_total)]
    chosen_makers = maker_arr[rng.integers(0, len(maker_arr), size=n_total)]

    # 3% of payments go to newly seen beneficiaries created for this day.
    is_new_ben = rng.random(n_total) < NEW_BENEFICIARY_PROB
    known_ben_choices = ben_arr[rng.integers(0, len(ben_arr), size=n_total)]
    chosen_bens: list[str] = []
    for i in range(n_total):
        if is_new_ben[i]:
            chosen_bens.append(f"ben-new-d{day_index:02d}-{i:05d}")
        else:
            chosen_bens.append(str(known_ben_choices[i]))

    # Step timing deltas in ms (strictly positive).
    d_val = rng.integers(VALIDATED_MIN_S, VALIDATED_MAX_S + 1, size=n_total) * 1_000
    d_app1 = rng.integers(APPROVED_MIN_S, APPROVED_MAX_S + 1, size=n_total) * 1_000
    d_app2 = rng.integers(60, 600, size=n_total) * 1_000
    d_lim = rng.integers(LIMIT_CHECKED_MIN_S, LIMIT_CHECKED_MAX_S + 1, size=n_total) * 1_000
    d_sreq = rng.integers(SIGN_REQUESTED_MIN_S, SIGN_REQUESTED_MAX_S + 1, size=n_total) * 1_000
    d_sig = rng.integers(50, SIGNED_MAX_MS + 1, size=n_total)
    d_set = rng.integers(50, SETTLED_MAX_MS + 1, size=n_total)

    use_usual = rng.random(n_total) < USUAL_CHECKER_PROB
    fallback_idx1 = rng.integers(0, len(checker_arr), size=n_total)
    fallback_idx2 = rng.integers(0, len(checker_arr), size=n_total)
    usual_pick = rng.integers(0, 1000, size=n_total)

    # Precompute row arrays for fast Arrow table construction.
    n_dual = int(
        np.sum(
            ((op_types == "outgoing_transfer") & (amounts > DUAL_APPROVAL_OUTGOING_JOD))
            | ((op_types == "salary_batch") & (amounts > DUAL_APPROVAL_SALARY_JOD))
        )
    )
    total_events = n_total * 7 + n_dual
    event_ids = _det_uuids(rng, total_events)

    ev_pay: list[str] = []
    ev_type: list[str] = []
    ev_svc: list[str] = []
    ev_actor: list[str] = []
    ev_op: list[str] = []
    ev_ch: list[str] = []
    ev_amt: list[str] = []
    ev_ben: list[str] = []
    ev_acc: list[str] = []
    ev_ts_ns: list[int] = []
    ev_payload: list[str] = []

    empty_payload = "{}"

    for i in range(n_total):
        pid = payment_ids[i]
        op = str(op_types[i])
        svc = str(init_svcs[i])
        ch = str(channels[i])
        amt_s = amount_strs[i]
        ben = chosen_bens[i]
        acc = str(chosen_accounts[i])
        maker = str(chosen_makers[i])
        pair = usual_pairs[maker]

        dual_threshold = (
            DUAL_APPROVAL_OUTGOING_JOD if op == "outgoing_transfer" else DUAL_APPROVAL_SALARY_JOD
        )
        need_dual = amounts[i] > dual_threshold

        if use_usual[i]:
            chk1 = pair[int(usual_pick[i]) % len(pair)]
        else:
            chk1 = str(checker_arr[int(fallback_idx1[i])])
        if chk1 == maker:
            chk1 = pair[0]

        chk2: str | None = None
        if need_dual:
            candidates = [c for c in pair if c != chk1 and c != maker]
            if use_usual[i] and candidates:
                chk2 = candidates[0]
            else:
                alt = str(checker_arr[int(fallback_idx2[i])])
                if alt == chk1 or alt == maker:
                    alt = next(c for c in checkers if c != chk1 and c != maker)
                chk2 = alt

        t0 = int(ts_created[i])
        t_val = t0 + int(d_val[i])
        t_app1 = t_val + int(d_app1[i])
        t_last_app = t_app1

        # CREATED
        ev_pay.append(pid)
        ev_type.append("CREATED")
        ev_svc.append(svc)
        ev_actor.append(maker)
        ev_op.append(op)
        ev_ch.append(ch)
        ev_amt.append(amt_s)
        ev_ben.append(ben)
        ev_acc.append(acc)
        ev_ts_ns.append(t0 * 1_000_000)
        ev_payload.append(empty_payload)

        # VALIDATED
        ev_pay.append(pid)
        ev_type.append("VALIDATED")
        ev_svc.append(svc)
        ev_actor.append(svc)
        ev_op.append(op)
        ev_ch.append(ch)
        ev_amt.append(amt_s)
        ev_ben.append(ben)
        ev_acc.append(acc)
        ev_ts_ns.append(t_val * 1_000_000)
        ev_payload.append(empty_payload)

        # APPROVED (1)
        ev_pay.append(pid)
        ev_type.append("APPROVED")
        ev_svc.append("approvals_svc")
        ev_actor.append(chk1)
        ev_op.append(op)
        ev_ch.append(ch)
        ev_amt.append(amt_s)
        ev_ben.append(ben)
        ev_acc.append(acc)
        ev_ts_ns.append(t_app1 * 1_000_000)
        ev_payload.append(empty_payload)

        # APPROVED (2) if dual approval required
        if chk2 is not None:
            t_app2 = t_app1 + int(d_app2[i])
            t_last_app = t_app2
            ev_pay.append(pid)
            ev_type.append("APPROVED")
            ev_svc.append("approvals_svc")
            ev_actor.append(chk2)
            ev_op.append(op)
            ev_ch.append(ch)
            ev_amt.append(amt_s)
            ev_ben.append(ben)
            ev_acc.append(acc)
            ev_ts_ns.append(t_app2 * 1_000_000)
            ev_payload.append(empty_payload)

        t_lim = t_last_app + int(d_lim[i])
        t_sreq = t_lim + int(d_sreq[i])
        t_sig = t_sreq + int(d_sig[i])
        t_set = t_sig + int(d_set[i])

        for e_type, e_svc, e_actor, e_ts in (
            ("LIMIT_CHECKED", "limits_svc", "limits_svc", t_lim),
            ("SIGN_REQUESTED", "guard", "guard", t_sreq),
            ("SIGNED", "signer_gateway", "signer_gateway", t_sig),
            ("SETTLED", "signer_gateway", "signer_gateway", t_set),
        ):
            ev_pay.append(pid)
            ev_type.append(e_type)
            ev_svc.append(e_svc)
            ev_actor.append(e_actor)
            ev_op.append(op)
            ev_ch.append(ch)
            ev_amt.append(amt_s)
            ev_ben.append(ben)
            ev_acc.append(acc)
            ev_ts_ns.append(e_ts * 1_000_000)
            ev_payload.append(empty_payload)

    is_attack = np.zeros(len(ev_pay), dtype=bool)
    table = pa.table(
        {
            "event_id": pa.array(event_ids, type=pa.string()),
            "payment_id": pa.array(ev_pay, type=pa.string()),
            "type": pa.array(ev_type, type=pa.string()),
            "service_id": pa.array(ev_svc, type=pa.string()),
            "actor_id": pa.array(ev_actor, type=pa.string()),
            "op_type": pa.array(ev_op, type=pa.string()),
            "channel": pa.array(ev_ch, type=pa.string()),
            "amount_jod": pa.array(ev_amt, type=pa.string()),
            "beneficiary_id": pa.array(ev_ben, type=pa.string()),
            "account_id": pa.array(ev_acc, type=pa.string()),
            "ts": pa.array(ev_ts_ns, type=pa.timestamp("ns", tz="UTC")),
            "payload": pa.array(ev_payload, type=pa.string()),
            "is_attack": pa.array(is_attack, type=pa.bool_()),
        },
        schema=EVENT_PARQUET_SCHEMA,
    )
    return table, n_total


def generate_dataset(
    *,
    days: int = 14,
    seed: int = 42,
    start_date: str = "2026-11-01",
    seed_dir: Path = REPO_ROOT / "data" / "seed",
    out_dir: Path = REPO_ROOT / "data" / "sim",
) -> dict[str, Any]:
    """Generate *days* parquet files and meta.json into *out_dir*."""
    out_dir.mkdir(parents=True, exist_ok=True)
    account_ids, beneficiary_ids, employees, pairs = _load_seed_data(seed_dir)
    makers = [e["id"] for e in employees if e["role"] == "maker"]
    checkers = [e["id"] for e in employees if e["role"] == "checker"]

    start = date.fromisoformat(start_date)
    all_days = [start + timedelta(days=i) for i in range(days)]
    payroll_day = _last_business_day_in_window(all_days)

    payments_per_day: dict[str, int] = {}
    for idx, day in enumerate(all_days, start=1):
        table, n_payments = _build_day_table(
            day_index=idx,
            day=day,
            seed=seed,
            account_ids=account_ids,
            beneficiary_ids=beneficiary_ids,
            makers=makers,
            checkers=checkers,
            usual_pairs=pairs,
            is_payroll_day=(day == payroll_day),
        )
        out_path = out_dir / f"day_{idx:02d}.parquet"
        pq.write_table(table, out_path, compression="zstd")
        payments_per_day[f"day_{idx:02d}"] = n_payments

    meta = {
        "seed": seed,
        "start_date": start_date,
        "days": days,
        "payroll_day": payroll_day.isoformat() if payroll_day else None,
        "payments_per_day": payments_per_day,
        "employees": employees,
    }
    (out_dir / "meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate simulated bank event logs (Parquet).")
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--start", type=str, default="2026-11-01")
    parser.add_argument("--seed-dir", type=Path, default=REPO_ROOT / "data" / "seed")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "sim")
    args = parser.parse_args()

    meta = generate_dataset(
        days=args.days,
        seed=args.seed,
        start_date=args.start,
        seed_dir=args.seed_dir,
        out_dir=args.out,
    )
    total = sum(meta["payments_per_day"].values())
    print(f"Generated {args.days} days ({total:,} payments) -> {args.out} (seed={args.seed})")


if __name__ == "__main__":
    main()
