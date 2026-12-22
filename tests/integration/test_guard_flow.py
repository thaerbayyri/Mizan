"""Integration test for end-to-end guard flow (P2-E)."""

from __future__ import annotations

import os
import ssl
from uuid import uuid4

import httpx
import pytest


def _mtls_ctx() -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile="infra/secrets/certs/ca.crt")
    ctx.load_cert_chain(
        "infra/secrets/certs/payments_svc.crt", "infra/secrets/certs/payments_svc.key"
    )
    return ctx


@pytest.mark.integration
def test_guard_health_and_unapproved_blocked() -> None:
    guard_url = os.getenv("GUARD_URL", "https://localhost:8443")
    with httpx.Client(verify=_mtls_ctx(), timeout=5.0) as client:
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
