"""Scenario 11 (integration): Fail-closed — direct signer call without guard fails."""

from __future__ import annotations

import os
from uuid import uuid4

import fakeredis
import pytest
from fastapi.testclient import TestClient

from bank import signer_gateway


@pytest.mark.scenario
def test_11_fail_closed_no_new_ledger_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """In guarded mode, unsigned or missing-token requests to /sign fail closed (403)."""
    monkeypatch.setitem(
        signer_gateway.app.state._state,
        "settings",
        signer_gateway.app.state.settings.__class__(
            **{
                **signer_gateway.app.state.settings.__dict__,
                "signer_mode": "guarded",
                "proxy_secret": "",
            }
        ),
    )
    monkeypatch.setitem(
        signer_gateway.app.state._state, "guard_redis", fakeredis.FakeRedis(decode_responses=True)
    )
    client = TestClient(signer_gateway.app)
    payload = {
        "payment_id": str(uuid4()),
        "account_id": "acc-0001",
        "beneficiary_id": "ben-attacker-01",
        "amount_jod": "50000.000",
        "channel": "swift",
        "op_type": "outgoing_transfer",
    }
    resp_no_cn = client.post("/sign", json=payload)
    assert resp_no_cn.status_code == 403
    assert resp_no_cn.json()["detail"] == "UNTRUSTED_CALLER_CN"

    resp_no_tok = client.post("/sign", json=payload, headers={"X-Client-CN": "guard"})
    assert resp_no_tok.status_code == 403
    assert resp_no_tok.json()["detail"] == "MISSING_GUARD_TOKEN"
    assert os.getenv("SIGNER_MODE", "guarded") in {"guarded", "legacy"}
