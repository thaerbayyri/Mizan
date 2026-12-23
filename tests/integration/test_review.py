"""Integration tests for review queue and breaker endpoints (P2-F)."""

from __future__ import annotations

import os
import ssl

import httpx
import pytest


def _mtls_ctx(service_id: str) -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile="infra/secrets/certs/ca.crt")
    ctx.load_cert_chain(
        f"infra/secrets/certs/{service_id}.crt",
        f"infra/secrets/certs/{service_id}.key",
    )
    return ctx


@pytest.mark.integration
def test_review_endpoints_reachable() -> None:
    guard_url = os.getenv("GUARD_URL", "https://localhost:8443")
    admin_token = os.getenv("GUARD_ADMIN_TOKEN", "local-admin-token-change-me")

    # Non-dashboard client cert must be blocked at guard_nginx (403).
    with httpx.Client(verify=_mtls_ctx("payments_svc"), timeout=5.0) as client:
        r_forbidden = client.get(f"{guard_url}/review", headers={"X-Admin-Token": admin_token})
        assert r_forbidden.status_code == 403

    # Dashboard client cert without X-Admin-Token must be rejected (401).
    with httpx.Client(verify=_mtls_ctx("dashboard"), timeout=5.0) as client:
        r_unauth = client.get(f"{guard_url}/review")
        assert r_unauth.status_code == 401

        r_rev = client.get(f"{guard_url}/review", headers={"X-Admin-Token": admin_token})
        assert r_rev.status_code == 200
        assert isinstance(r_rev.json(), list)

        r_brk = client.get(f"{guard_url}/breaker", headers={"X-Admin-Token": admin_token})
        assert r_brk.status_code == 200
        assert "global_frozen" in r_brk.json()
