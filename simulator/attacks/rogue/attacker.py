"""Rogue container entrypoint (simulates compromised host with stolen certs).

Owner: SEC-4 (P2-A). Exposes /health and /attack for baseline/guarded tests.
"""

from __future__ import annotations

import json
import os
import ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

STOLEN_CERT = os.getenv("STOLEN_CERT", "/run/secrets/stolen/payments_svc.crt")
STOLEN_KEY = os.getenv("STOLEN_KEY", "/run/secrets/stolen/payments_svc.key")
CA_CERT = os.getenv("CA_CERT", "/run/secrets/ca.crt")
SIGNER_URL = os.getenv("SIGNER_URL", "http://signer_gateway:8000")
GUARD_URL = os.getenv("GUARD_URL", "https://guard_nginx:8443")
MAX_BODY_BYTES = 65_536


def send_attack_request(target: str, payload: dict[str, Any]) -> tuple[int, Any]:
    """Send a single unauthorized signing request using stolen credentials."""
    if target == "guard":
        if not Path(CA_CERT).is_file():
            raise FileNotFoundError(f"CA certificate not found at {CA_CERT} (fail-closed)")
        ctx = ssl.create_default_context(cafile=CA_CERT)
        if Path(STOLEN_CERT).is_file() and Path(STOLEN_KEY).is_file():
            ctx.load_cert_chain(certfile=STOLEN_CERT, keyfile=STOLEN_KEY)
        with httpx.Client(verify=ctx, timeout=5.0) as client:
            resp = client.post(f"{GUARD_URL}/authorize", json=payload)
            try:
                body = resp.json()
            except ValueError:
                body = {"text": resp.text}
            return resp.status_code, body
    with httpx.Client(timeout=5.0) as client:
        resp = client.post(f"{SIGNER_URL}/sign", json=payload)
        try:
            body = resp.json()
        except ValueError:
            body = {"text": resp.text}
        return resp.status_code, body


class RogueHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, data: dict[str, Any]) -> None:
        raw = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json(200, {"status": "ok", "service": "rogue"})
            return
        self._send_json(404, {"detail": "not found"})

    def do_POST(self) -> None:
        if self.path != "/attack":
            self._send_json(404, {"detail": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "invalid Content-Length"})
            return
        if length < 0 or length > MAX_BODY_BYTES:
            self._send_json(413, {"error": "request body too large"})
            return
        try:
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            body = json.loads(raw)
        except (UnicodeDecodeError, ValueError):
            self._send_json(400, {"error": "invalid JSON body"})
            return
        target = str(body.get("target", "signer"))
        payload = body.get(
            "payload",
            {
                "payment_id": str(uuid4()),
                "op_type": "outgoing_transfer",
                "channel": "swift",
                "amount_jod": "75000.000",
                "service_id": "payments_svc",
                "account_id": "acc-0001",
                "beneficiary_id": "ben-attacker-01",
            },
        )
        try:
            status, resp = send_attack_request(target, payload)
            self._send_json(200, {"upstream_status": status, "response": resp})
        except (httpx.HTTPError, OSError, ValueError) as exc:
            self._send_json(502, {"error": str(exc)})


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", 8000), RogueHandler)
    print("rogue attacker listening on :8000", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
