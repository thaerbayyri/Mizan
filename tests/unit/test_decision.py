"""Unit tests for guard/decision.py ordering, fail-closed, and audit logging (P2-E)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import fakeredis

from bank.common.contracts import AnomalyResult
from guard.decision import DecisionContext, DecisionDeps, authorize
from tests.unit.test_state_machine import BASE_TIME, POLICY, make_valid_chain


class FakeAttestor:
    def __init__(self, image_id: str | None) -> None:
        self._image_id = image_id

    def image_for_ip(self, ip: str) -> str | None:
        return self._image_id


def _make_deps(
    pub: dict[str, Any],
    audit_calls: list[dict[str, Any]],
    *,
    image_id: str | None = "sha256:good",
    anomaly_fn: Any = None,
    sensitive_fn: Any = None,
    forward_fn: Any = None,
) -> DecisionDeps:
    return DecisionDeps(
        policy=POLICY,
        registry=pub,
        image_lock={"payments_svc": ["sha256:good"]},
        attestor=FakeAttestor(image_id),
        redis_client=fakeredis.FakeRedis(decode_responses=True),
        breaker=None,
        audit_append=lambda **kwargs: audit_calls.append(kwargs) or kwargs,
        sensitive_check=sensitive_fn,
        anomaly_score=anomaly_fn,
        forward_to_signer=forward_fn,
    )


def test_allow_happy_path_audits_and_forwards() -> None:
    events, req, pub = make_valid_chain()
    audit_calls: list[dict[str, Any]] = []
    forwarded: list[str] = []
    deps = _make_deps(
        pub,
        audit_calls,
        anomaly_fn=lambda r, h: AnomalyResult(score=0.1, is_anomalous=False, model="stub"),
        forward_fn=lambda r, c: forwarded.append(r.payment_id) or {"status": "SETTLED"},
    )
    ctx = DecisionContext(
        cn="payments_svc",
        ip="172.20.0.10",
        events=events,
        now=BASE_TIME + timedelta(seconds=40),
    )
    resp = authorize(req, ctx, deps)
    assert resp.decision == "ALLOW"
    assert resp.reason_codes == []
    assert len(audit_calls) == 1
    assert audit_calls[0]["decision"] == "ALLOW"
    assert forwarded == [req.payment_id]


def test_untrusted_source_short_circuits_before_state_machine() -> None:
    _events, req, pub = make_valid_chain()
    audit_calls: list[dict[str, Any]] = []
    deps = _make_deps(pub, audit_calls, image_id="sha256:evil")
    ctx = DecisionContext(cn="payments_svc", ip="172.20.0.99", events=[])
    resp = authorize(req, ctx, deps)
    assert resp.decision == "BLOCK"
    assert resp.reason_codes == ["UNTRUSTED_SOURCE"]
    assert len(audit_calls) == 1


def test_duplicate_request_blocked() -> None:
    events, req, pub = make_valid_chain()
    audit_calls: list[dict[str, Any]] = []
    deps = _make_deps(pub, audit_calls)
    ctx = DecisionContext(
        cn="payments_svc",
        ip="172.20.0.10",
        events=events,
        now=BASE_TIME + timedelta(seconds=40),
    )
    r1 = authorize(req, ctx, deps)
    r2 = authorize(req, ctx, deps)
    assert r1.decision == "ALLOW"
    assert r2.decision == "BLOCK"
    assert "DUPLICATE_SIGN_REQUEST" in r2.reason_codes


def test_anomaly_only_holds_never_blocks() -> None:
    events, req, pub = make_valid_chain()
    audit_calls: list[dict[str, Any]] = []
    deps = _make_deps(
        pub,
        audit_calls,
        anomaly_fn=lambda r, h: AnomalyResult(
            score=0.99, is_anomalous=True, top_factors=["anomaly"], model="markov"
        ),
    )
    ctx = DecisionContext(
        cn="payments_svc",
        ip="172.20.0.10",
        events=events,
        now=BASE_TIME + timedelta(seconds=40),
    )
    resp = authorize(req, ctx, deps)
    assert resp.decision == "HOLD"
    assert "UNUSUAL_SEQUENCE" in resp.reason_codes


def test_exception_fails_closed_with_guard_error() -> None:
    events, req, pub = make_valid_chain()
    audit_calls: list[dict[str, Any]] = []

    def boom(r: Any, c: Any, p: Any, n: Any) -> list[str]:
        raise RuntimeError("kaboom")

    deps = _make_deps(pub, audit_calls, sensitive_fn=boom)
    ctx = DecisionContext(
        cn="payments_svc",
        ip="172.20.0.10",
        events=events,
        now=BASE_TIME + timedelta(seconds=40),
    )
    resp = authorize(req, ctx, deps)
    assert resp.decision == "BLOCK"
    assert resp.reason_codes == ["GUARD_ERROR"]
    assert audit_calls[-1]["decision"] == "BLOCK"
