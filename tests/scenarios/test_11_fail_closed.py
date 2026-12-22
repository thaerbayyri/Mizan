"""Scenario 11 (integration): Fail-closed — direct signer call without guard fails."""

from __future__ import annotations

import os
from uuid import uuid4

import httpx
import pytest


@pytest.mark.integration
@pytest.mark.scenario
def test_11_fail_closed_no_new_ledger_rows() -> None:
    signer_url = os.getenv("SIGNER_URL", "http://localhost:8005")
    with httpx.Client(timeout=5.0) as client:
        before = client.get(f"{signer_url}/stats").json()
        if before.get("mode") != "guarded":
            pytest.skip("Signer is not running in guarded mode")

        payload = {
            "payment_id": str(uuid4()),
            "account_id": "acc-0001",
            "beneficiary_id": "ben-attacker-01",
            "amount_jod": "50000.000",
            "channel": "swift",
            "op_type": "outgoing_transfer",
        }
        resp = client.post(f"{signer_url}/sign", json=payload)
        assert resp.status_code == 403
        after = client.get(f"{signer_url}/stats").json()
        assert after["settled_count"] == before["settled_count"]
