"""Unit tests for guard/state_machine.py and guard/idempotency.py (P2-B)."""

from __future__ import annotations

import itertools
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import fakeredis
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from bank.common.contracts import AuthorizeRequest, Event
from bank.common.signing import sign_event
from guard.idempotency import claim
from guard.policies import load_policy
from guard.state_machine import evaluate

POLICY = load_policy("guard/policies.yaml")
BASE_TIME = datetime(2026, 11, 22, 10, 0, 0, tzinfo=UTC)


def _fmt(dt: datetime) -> str:
    return f"{dt.strftime('%Y-%m-%dT%H:%M:%S')}.{dt.microsecond // 1000:03d}Z"


def _make_keys() -> tuple[dict[str, Ed25519PrivateKey], dict[str, object]]:
    services = ["payments_svc", "payroll_svc", "approvals_svc", "limits_svc", "guard"]
    priv = {s: Ed25519PrivateKey.generate() for s in services}
    pub = {s: priv[s].public_key() for s in services}
    return priv, pub


def make_valid_chain(
    *,
    amount_jod: str = "12500.000",
    payment_id: str | None = None,
    dual: bool = False,
    maker: str = "emp-0001",
    checker: str = "emp-0002",
    checker2: str = "emp-0003",
    priv_keys: dict[str, Ed25519PrivateKey] | None = None,
) -> tuple[list[Event], AuthorizeRequest, dict[str, object]]:
    if priv_keys is None:
        priv_keys, pub = _make_keys()
    else:
        pub = {s: k.public_key() for s, k in priv_keys.items()}
    pid = payment_id or str(uuid4())
    steps: list[tuple[str, str, str, int]] = [
        ("CREATED", "payments_svc", maker, 0),
        ("VALIDATED", "payments_svc", "payments_svc", 5),
        ("APPROVED", "approvals_svc", checker, 15),
    ]
    if dual:
        steps.append(("APPROVED", "approvals_svc", checker2, 25))
    steps.append(("LIMIT_CHECKED", "limits_svc", "limits_svc", 35))

    events = [
        sign_event(
            Event(
                event_id=str(uuid4()),
                payment_id=pid,
                type=ev_type,  # type: ignore[arg-type]
                service_id=svc,
                actor_id=actor,
                op_type="outgoing_transfer",
                channel="swift",
                amount_jod=amount_jod,
                beneficiary_id="ben-00001",
                account_id="acc-00001",
                ts=_fmt(BASE_TIME + timedelta(seconds=offset)),
                payload={},
                sig="",
            ),
            priv_keys[svc],
        )
        for ev_type, svc, actor, offset in steps
    ]
    req = AuthorizeRequest(
        payment_id=pid,
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod=amount_jod,
        service_id="payments_svc",
    )
    return events, req, pub


def test_valid_chain_passes_under_5ms() -> None:
    events, req, pub = make_valid_chain()
    now = BASE_TIME + timedelta(seconds=40)
    t0 = time.perf_counter()
    res = evaluate(events, req, POLICY, pub, now=now)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert res.ok is True
    assert res.reasons == []
    assert elapsed_ms < 5.0


def test_all_wrong_permutations_fail() -> None:
    events, req, pub = make_valid_chain()
    now = BASE_TIME + timedelta(seconds=40)
    for perm in itertools.permutations(events):
        if list(perm) == events:
            continue
        res = evaluate(list(perm), req, POLICY, pub, now=now)
        assert res.ok is False
        assert "INCOMPLETE_CHAIN" in res.reasons


def test_bad_signature_detected() -> None:
    events, req, pub = make_valid_chain()
    events[2] = events[2].model_copy(update={"amount_jod": "99999.000"})
    res = evaluate(events, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=40))
    assert not res.ok
    assert "BAD_EVENT_SIGNATURE" in res.reasons
    assert "CHAIN_MISMATCH" in res.reasons


def test_unauthorized_emitter_detected() -> None:
    priv, pub = _make_keys()
    events, req, _ = make_valid_chain(priv_keys=priv)
    forged = sign_event(
        events[2].model_copy(update={"service_id": "limits_svc"}), priv["limits_svc"]
    )
    events[2] = forged
    res = evaluate(events, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=40))
    assert not res.ok
    assert "UNAUTHORIZED_EMITTER" in res.reasons


def test_maker_is_checker_detected() -> None:
    events, req, pub = make_valid_chain(maker="emp-0001", checker="emp-0001")
    res = evaluate(events, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=40))
    assert not res.ok
    assert "MAKER_IS_CHECKER" in res.reasons


def test_dual_approval_required_above_threshold() -> None:
    events_single, req_single, pub = make_valid_chain(amount_jod="60000.000", dual=False)
    res_fail = evaluate(
        events_single, req_single, POLICY, pub, now=BASE_TIME + timedelta(seconds=40)
    )
    assert not res_fail.ok
    assert "DUAL_APPROVAL_MISSING" in res_fail.reasons

    events_dual, req_dual, pub2 = make_valid_chain(amount_jod="60000.000", dual=True)
    res_ok = evaluate(events_dual, req_dual, POLICY, pub2, now=BASE_TIME + timedelta(seconds=40))
    assert res_ok.ok is True


def test_step_timeout_detected() -> None:
    events, req, pub = make_valid_chain()
    res = evaluate(events, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=400))
    assert not res.ok
    assert "STEP_TIMEOUT" in res.reasons


def test_idempotency_claim_once() -> None:
    r = fakeredis.FakeRedis(decode_responses=True)
    pid = str(uuid4())
    assert claim(pid, r) is True
    assert claim(pid, r) is False
