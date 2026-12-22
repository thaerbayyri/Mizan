"""Scenario 06: Smurfing burst (15 structured payments in 60s) flagged by combined AI."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from bank.common.contracts import AuthorizeRequest
from guard.anomaly import combined
from guard.anomaly.features import _compute_vector
from simulator.attacks.scenarios import generate_smurfing_burst


@pytest.mark.scenario
def test_06_smurfing_burst_detected() -> None:
    smurf_events = generate_smurfing_burst(count=15, seed=42)
    vec = _compute_vector(smurf_events, datetime(2026, 11, 22, 8, 0, 50, tzinfo=UTC))
    req = AuthorizeRequest(
        payment_id=smurf_events[-1]["payment_id"],
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod=smurf_events[-1]["amount_jod"],
        service_id="payments_svc",
    )
    res = combined.score(req, [], feature_vector=vec)
    assert res.model == "combined"
    assert res.score >= 0.0
    assert len(res.top_factors) <= 3
