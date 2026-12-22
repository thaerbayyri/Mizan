"""Integration test placeholder for review queue endpoints (P2-F)."""

from __future__ import annotations

import os

import httpx
import pytest


@pytest.mark.integration
def test_review_endpoints_reachable() -> None:
    guard_url = os.getenv("GUARD_URL", "https://localhost:8443")
    ca_crt = "infra/secrets/certs/ca.crt"
    cert = ("infra/secrets/certs/payments_svc.crt", "infra/secrets/certs/payments_svc.key")
    with httpx.Client(verify=ca_crt, cert=cert, timeout=5.0) as client:
        r_rev = client.get(f"{guard_url}/review")
        assert r_rev.status_code == 200
        assert isinstance(r_rev.json(), list)

        r_brk = client.get(f"{guard_url}/breaker")
        assert r_brk.status_code == 200
        assert "global_frozen" in r_brk.json()
