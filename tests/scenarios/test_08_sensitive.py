"""Scenario 08: Sensitive operations (grant_permission, change_limit) always HOLD."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from bank.common.contracts import AuthorizeRequest
from guard.policies import load_policy
from guard.sensitive_ops import check

POLICY = load_policy("guard/policies.yaml")


@pytest.mark.scenario
@pytest.mark.parametrize("op_type", ["grant_permission", "change_limit"])
def test_08_sensitive_ops_hold(op_type: str) -> None:
    req = AuthorizeRequest(
        payment_id=str(uuid4()),
        op_type=op_type,  # type: ignore[arg-type]
        channel="swift",
        amount_jod="500.000",
        service_id="payments_svc",
    )
    codes = check(req, None, POLICY, now=datetime(2026, 11, 22, 8, 0, tzinfo=UTC))
    assert "SENSITIVE_OP" in codes
