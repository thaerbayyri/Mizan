"""Integration test for end-to-end guard flow (P2-E)."""

from __future__ import annotations

import os
from uuid import uuid4

import httpx
import pytest


@pytest.mark.integration
def test_guard_health_and_unapproved_blocked() -> None:
    guard_url = os.getenv("GUARD_URL", "https://localhost:8443")
    ca_crt = "infra/secrets/certs/ca.crt"
    cert = ("infra/secrets/certs/payments_svc.crt", "infra/secrets/certs/payments_svc.key")
    with httpx.Client(verify=ca_crt, cert=cert, timeout=5.0) as client:
        health = client.get(f"{guard_url}/health")
        assert health.status_code == 200
        assert health.json()["policy_loaded"] is True

        resp = client.post(
            f"{guard_url}/authorize",
            json={
                "payment_id": str(uuid4()),
                "op_type": "outgoing_transfer",
                "channel": "swift",
                "amount_jod": "5000.000",
                "service_id": "payments_svc",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["decision"] == "BLOCK"
        assert len(body["reasons_ar"]) >= 1
