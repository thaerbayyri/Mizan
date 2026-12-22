"""Scenario 03: Maker approving own payment fails (MAKER_IS_CHECKER)."""

from __future__ import annotations

from datetime import timedelta

import pytest

from guard.state_machine import evaluate
from tests.unit.test_state_machine import BASE_TIME, POLICY, make_valid_chain


@pytest.mark.scenario
def test_03_maker_approves_own_payment() -> None:
    events, req, pub = make_valid_chain(maker="emp-0042", checker="emp-0042")
    res = evaluate(events, req, POLICY, pub, now=BASE_TIME + timedelta(seconds=40))
    assert res.ok is False
    assert "MAKER_IS_CHECKER" in res.reasons
