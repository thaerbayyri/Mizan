"""Scenario 01 (integration): Rogue container with stolen cert is blocked by guard."""

from __future__ import annotations

import os
import ssl
from uuid import uuid4

import httpx
import pytest


@pytest.mark.integration
@pytest.mark.scenario
def test_01_rogue_container_blocked() -> None:
    guard_url = os.getenv("GUARD_URL", "https://localhost:8443")
    ca_crt = "infra/secrets/certs/ca.crt"
    rogue_crt = "infra/secrets/certs/stolen/payments_svc.crt"
    rogue_key = "infra/secrets/certs/stolen/payments_svc.key"

    payload = {
        "payment_id": str(uuid4()),
        "op_type": "outgoing_transfer",
        "channel": "swift",
        "amount_jod": "25000.000",
        "service_id": "payments_svc",
    }

    # Request without client certificate must be rejected by nginx (400).
    no_cert_ctx = ssl.create_default_context(cafile=ca_crt)
    with httpx.Client(verify=no_cert_ctx, timeout=5.0) as client:
        resp_no_cert = client.post(f"{guard_url}/authorize", json=payload)
    assert resp_no_cert.status_code == 400

    # Request from host (unattested IP) with stolen cert must be BLOCKed with UNTRUSTED_SOURCE.
    rogue_ctx = ssl.create_default_context(cafile=ca_crt)
    rogue_ctx.load_cert_chain(rogue_crt, rogue_key)
    with httpx.Client(verify=rogue_ctx, timeout=5.0) as client:
        resp = client.post(f"{guard_url}/authorize", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "BLOCK"
    assert "UNTRUSTED_SOURCE" in body["reason_codes"]
