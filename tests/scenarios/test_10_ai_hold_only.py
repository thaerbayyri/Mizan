"""Scenario 10: AI anomaly score can ONLY HOLD (UNUSUAL_SEQUENCE), never BLOCK alone."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import fakeredis
import pytest

from bank.common.contracts import AnomalyResult
from guard.decision import DecisionContext, DecisionDeps, authorize
from tests.unit.test_state_machine import BASE_TIME, POLICY, make_valid_chain


class _GoodAttestor:
    def image_for_ip(self, ip: str) -> str:
        return "sha256:good"


@pytest.mark.scenario
def test_10_ai_only_holds_never_blocks() -> None:
    events, req, pub = make_valid_chain()
    audit_calls: list[dict[str, Any]] = []
    deps = DecisionDeps(
        policy=POLICY,
        registry=pub,
        image_lock={"payments_svc": ["sha256:good"]},
        attestor=_GoodAttestor(),
        redis_client=fakeredis.FakeRedis(decode_responses=True),
        breaker=None,
        audit_append=lambda **kwargs: audit_calls.append(kwargs) or kwargs,
        anomaly_score=lambda r, h: AnomalyResult(
            score=1.0, is_anomalous=True, top_factors=["Unusual sequence"], model="combined"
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
    assert resp.decision not in {"BLOCK", "FREEZE"}
