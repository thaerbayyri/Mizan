"""Scenario 08: Sensitive operations always route to HOLD through decision.authorize()."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import fakeredis
import pytest

from bank.common.contracts import AuthorizeRequest, Event
from bank.common.signing import sign_event
from guard import sensitive_ops
from guard.decision import DecisionContext, DecisionDeps, authorize
from guard.policies import load_policy
from tests.unit.test_state_machine import _make_keys

POLICY = load_policy("guard/policies.yaml")
BASE_TIME = datetime(2026, 11, 22, 8, 0, 0, tzinfo=UTC)  # Sun 11:00 Amman (business hours)


class _GoodAttestor:
    def image_for_ip(self, ip: str) -> str:
        return "sha256:" + "a" * 64


@pytest.mark.scenario
@pytest.mark.parametrize("op_type", ["grant_permission", "change_limit", "add_beneficiary_bulk"])
def test_08_sensitive_ops_hold(op_type: str) -> None:
    priv, pub = _make_keys()
    pid = str(uuid4())
    steps = [
        ("CREATED", "payments_svc", "emp-maker-1", 0),
        ("VALIDATED", "payments_svc", "payments_svc", 5),
        ("APPROVED", "approvals_svc", "emp-checker-1", 15),
        ("LIMIT_CHECKED", "limits_svc", "limits_svc", 25),
    ]
    events = [
        sign_event(
            Event(
                event_id=str(uuid4()),
                payment_id=pid,
                type=ev_type,  # type: ignore[arg-type]
                service_id=svc,
                actor_id=actor,
                op_type=op_type,  # type: ignore[arg-type]
                channel="swift",
                amount_jod="500.000",
                beneficiary_id="ben-0001",
                account_id="acc-0001",
                ts=f"{(BASE_TIME + timedelta(seconds=off)).strftime('%Y-%m-%dT%H:%M:%S')}.000Z",
                payload={},
                sig="",
            ),
            priv[svc],
        )
        for ev_type, svc, actor, off in steps
    ]
    req = AuthorizeRequest(
        payment_id=pid,
        op_type=op_type,  # type: ignore[arg-type]
        channel="swift",
        amount_jod="500.000",
        service_id="payments_svc",
        account_id="acc-0001",
        beneficiary_id="ben-0001",
    )
    audit_rows: list[dict[str, Any]] = []
    deps = DecisionDeps(
        policy=POLICY,
        registry=pub,
        image_lock={"payments_svc": ["sha256:" + "a" * 64]},
        attestor=_GoodAttestor(),
        redis_client=fakeredis.FakeRedis(decode_responses=True),
        breaker=None,
        audit_append=lambda **kw: audit_rows.append(kw) or kw,
        sensitive_check=sensitive_ops.check_for_decision,
    )
    ctx = DecisionContext(
        cn="payments_svc",
        ip="172.20.0.10",
        events=events,
        account_id="acc-0001",
        beneficiary_id="ben-0001",
        now=BASE_TIME + timedelta(seconds=35),
    )
    resp = authorize(req, ctx, deps)
    assert resp.decision == "HOLD"
    assert "SENSITIVE_OP" in resp.reason_codes
