"""Scenario 09: Collusion chain (valid order, new pair, 02:30 Amman, new ben) detected.

- Part 1 (AI-2 / P3-A): Markov-level check (< 2 ms, high score, Arabic factors).
- Part 2 (AI-3 / P3-C): Combined scorer check (model="combined", is_anomalous=True).
"""

from __future__ import annotations

import time
from types import SimpleNamespace

import joblib
import pytest

from bank.common.contracts import AuthorizeRequest
from guard.anomaly import combined
from guard.anomaly.markov import MarkovModel
from guard.anomaly.tokens import tokenize
from simulator.attacks.scenarios import generate_collusion_chains


@pytest.mark.scenario
def test_09_collusion_detected_by_markov_and_combined() -> None:
    chain = generate_collusion_chains(count=1, seed=42)[0]
    ns_events = [SimpleNamespace(**e) for e in chain]

    # Part 1: Markov level
    markov = MarkovModel.load("guard/anomaly/models/markov.joblib")
    ctx = joblib.load("guard/anomaly/models/token_context.joblib")
    toks = tokenize(ns_events, ctx)  # type: ignore[arg-type]
    markov.score(toks, service_id="payments_svc")  # warm up
    t0 = time.perf_counter()
    m_score, m_factors = markov.score(toks, service_id="payments_svc")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 2.0
    assert m_score >= 0.99
    assert any("\u0600" <= ch <= "\u06ff" for f in m_factors for ch in f)

    # Part 2: Combined scorer
    req = AuthorizeRequest(
        payment_id=chain[0]["payment_id"],
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod=chain[0]["amount_jod"],
        service_id="payments_svc",
    )
    res = combined.score(req, ns_events)  # type: ignore[arg-type]
    assert res.model == "combined"
    assert res.is_anomalous is True
    assert len(res.top_factors) <= 3
