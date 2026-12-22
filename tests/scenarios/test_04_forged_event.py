"""Scenario 04: Forged or unauthorized APPROVED event fails signature/emitter checks."""

from __future__ import annotations

from datetime import timedelta

import pytest

from bank.common.signing import sign_event
from guard.state_machine import evaluate
from tests.unit.test_state_machine import BASE_TIME, POLICY, _make_keys, make_valid_chain


@pytest.mark.scenario
def test_04_forged_approved_event() -> None:
    priv, pub = _make_keys()
    events, req, _ = make_valid_chain(priv_keys=priv)
    # Signed by wrong service (limits_svc pretending to be approvals_svc).
    events[2] = sign_event(events[2], priv["limits_svc"])
    res = evaluate(events, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=40))
    assert res.ok is False
    assert "BAD_EVENT_SIGNATURE" in res.reasons

    # Re-labelled to limits_svc -> valid sig, unauthorized emitter.
    events[2] = sign_event(
        events[2].model_copy(update={"service_id": "limits_svc"}), priv["limits_svc"]
    )
    res2 = evaluate(events, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=40))
    assert res2.ok is False
    assert "UNAUTHORIZED_EMITTER" in res2.reasons
