"""Unit tests validating tests/fixtures/sample_events.json against frozen contracts."""

from __future__ import annotations

import itertools
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from bank.common.contracts import Event
from simulator.common import is_business_hours, to_amman

FIXTURE_PATH = Path(__file__).resolve().parents[1] / "fixtures" / "sample_events.json"

ALLOWED_STATES = [
    "CREATED",
    "VALIDATED",
    "APPROVED",
    "LIMIT_CHECKED",
    "SIGN_REQUESTED",
    "SIGNED",
    "SETTLED",
]


def _parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts)


def _dedupe_consecutive(types: list[str]) -> list[str]:
    result: list[str] = []
    for t in types:
        if not result or result[-1] != t:
            result.append(t)
    return result


def test_fixture_counts_and_labels() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    payments = data["payments"]
    anomalies = data["anomalies"]

    assert len(payments) == 190
    outgoing = [p for p in payments if p["events"][0]["op_type"] == "outgoing_transfer"]
    salary = [p for p in payments if p["events"][0]["op_type"] == "salary_batch"]
    assert len(outgoing) == 170
    assert len(salary) == 20
    assert all(p["label"] == "normal" for p in payments)

    collusion = [a for a in anomalies if a["label"] == "collusion"]
    smurfing = [a for a in anomalies if a["label"] == "smurfing"]
    assert len(collusion) == 5
    assert len(smurfing) == 5


def test_all_events_match_contract_and_order() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    pairs: dict[str, list[str]] = data["maker_checker_pairs"]

    for group_name in ("payments", "anomalies"):
        for payment in data[group_name]:
            raw_events = payment["events"]
            events = [Event(**e) for e in raw_events]
            assert all(e.sig == "unsigned" for e in events)
            assert all(e.payment_id == payment["payment_id"] for e in events)

            types = [e.type for e in events]
            assert _dedupe_consecutive(types) == ALLOWED_STATES

            timestamps = [_parse_ts(e.ts) for e in events]
            assert timestamps == sorted(timestamps)
            assert all(b > a for a, b in itertools.pairwise(timestamps))

            maker = events[0].actor_id
            approvers = [e.actor_id for e in events if e.type == "APPROVED"]
            assert maker not in approvers
            assert len(set(approvers)) == len(approvers)

            amount = Decimal(events[0].amount_jod)
            if payment["label"] == "normal":
                assert is_business_hours(timestamps[0])
                assert all(chk in pairs[maker] for chk in approvers)
                if events[0].op_type == "outgoing_transfer" and amount > Decimal("50000.000"):
                    assert len(approvers) == 2
                if events[0].op_type == "salary_batch":
                    assert events[0].service_id == "payroll_svc"
                    if amount > Decimal("200000.000"):
                        assert len(approvers) == 2


def test_anomaly_characteristics() -> None:
    data = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    pairs: dict[str, list[str]] = data["maker_checker_pairs"]
    anomalies = data["anomalies"]

    collusion = [a for a in anomalies if a["label"] == "collusion"]
    for item in collusion:
        start_local = to_amman(_parse_ts(item["events"][0]["ts"]))
        assert (start_local.hour, start_local.minute) == (2, 30)
        maker = item["events"][0]["actor_id"]
        checker = next(e["actor_id"] for e in item["events"] if e["type"] == "APPROVED")
        assert checker not in pairs[maker]

    smurfing = [a for a in anomalies if a["label"] == "smurfing"]
    starts = [_parse_ts(item["events"][0]["ts"]) for item in smurfing]
    assert (max(starts) - min(starts)).total_seconds() <= 180
    accounts = {item["events"][0]["account_id"] for item in smurfing}
    assert len(accounts) == len(smurfing)
