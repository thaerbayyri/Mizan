"""Scenario 02: Payment without APPROVED event is rejected (INCOMPLETE_CHAIN)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from guard.state_machine import evaluate
from tests.unit.test_state_machine import BASE_TIME, POLICY, make_valid_chain


@pytest.mark.scenario
def test_02_no_approval_fails_incomplete_chain() -> None:
    events, req, pub = make_valid_chain()
    no_approval = [ev for ev in events if ev.type != "APPROVED"]
    res = evaluate(no_approval, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=40))
    assert res.ok is False
    assert "INCOMPLETE_CHAIN" in res.reasons
