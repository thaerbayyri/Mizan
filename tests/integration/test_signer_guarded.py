"""Integration tests for guarded signer_gateway (P2-D)."""

from __future__ import annotations

import os
from uuid import uuid4

import httpx
import pytest


@pytest.mark.integration
def test_signer_guarded_rejects_unauthenticated() -> None:
    signer_url = os.getenv("SIGNER_URL", "http://localhost:8005")
    with httpx.Client(timeout=5.0) as client:
        stats = client.get(f"{signer_url}/stats").json()
        if stats.get("mode") != "guarded":
            pytest.skip("Signer is not running in guarded mode")

        payload = {
            "payment_id": str(uuid4()),
            "account_id": "acc-0001",
            "beneficiary_id": "ben-0001",
            "amount_jod": "100.000",
            "channel": "swift",
            "op_type": "outgoing_transfer",
        }
        # Wrong CN and missing token -> 403
        r1 = client.post(f"{signer_url}/sign", json=payload)
        assert r1.status_code == 403
        r2 = client.post(f"{signer_url}/sign", json=payload, headers={"X-Client-CN": "guard"})
        assert r2.status_code == 403
