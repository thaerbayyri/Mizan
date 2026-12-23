"""Locust load test measuring mTLS POST /authorize latency through guard_nginx.

Owner: SEC-3 (P4-C).
"""

from __future__ import annotations

import os
import ssl
from pathlib import Path
from uuid import uuid4

import httpx
from locust import User, between, events, task

CA_CRT = Path(os.getenv("CA_CERT_PATH", "infra/secrets/certs/ca.crt"))
CLIENT_CRT = Path(os.getenv("CLIENT_CERT_PATH", "infra/secrets/certs/payments_svc.crt"))
CLIENT_KEY = Path(os.getenv("CLIENT_KEY_PATH", "infra/secrets/certs/payments_svc.key"))
GUARD_HOST = os.getenv("GUARD_URL", "https://localhost:8443")


def _build_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context(cafile=str(CA_CRT))
    ctx.load_cert_chain(certfile=str(CLIENT_CRT), keyfile=str(CLIENT_KEY))
    return ctx


class AuthorizeUser(User):
    wait_time = between(0.01, 0.05)

    def on_start(self) -> None:
        self._client = httpx.Client(verify=_build_ssl_context(), timeout=5.0)

    def on_stop(self) -> None:
        self._client.close()

    @task
    def authorize(self) -> None:
        payload = {
            "payment_id": str(uuid4()),
            "op_type": "outgoing_transfer",
            "channel": "cliq",
            "amount_jod": "150.000",
            "service_id": "payments_svc",
        }
        url = f"{self.host or GUARD_HOST}/authorize"
        try:
            with self._client.stream("POST", url, json=payload) as resp:
                resp.read()
                elapsed_ms = resp.elapsed.total_seconds() * 1000.0
                if resp.status_code == 200:
                    events.request.fire(
                        request_type="POST",
                        name="/authorize",
                        response_time=elapsed_ms,
                        response_length=len(resp.content),
                        exception=None,
                    )
                else:
                    events.request.fire(
                        request_type="POST",
                        name="/authorize",
                        response_time=elapsed_ms,
                        response_length=len(resp.content),
                        exception=RuntimeError(f"HTTP {resp.status_code}"),
                    )
        except (httpx.HTTPError, OSError, ValueError) as exc:
            events.request.fire(
                request_type="POST",
                name="/authorize",
                response_time=0.0,
                response_length=0,
                exception=exc,
            )
