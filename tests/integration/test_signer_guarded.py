"""Integration tests for guarded signer_gateway (P2-D)."""

from __future__ import annotations

import json
import subprocess
from uuid import uuid4

import pytest


@pytest.mark.integration
def test_signer_guarded_rejects_unauthenticated() -> None:
    """Verify isolated signer_gateway (on signer_internal) rejects unauthenticated /sign calls."""
    payload = {
        "payment_id": str(uuid4()),
        "account_id": "acc-0001",
        "beneficiary_id": "ben-0001",
        "amount_jod": "100.000",
        "channel": "swift",
        "op_type": "outgoing_transfer",
    }
    probe = (
        "import json, os, sys, httpx\n"
        "payload = json.loads(sys.stdin.read())\n"
        "mode = os.getenv('SIGNER_MODE', 'guarded')\n"
        "if mode != 'guarded':\n"
        "    print(json.dumps({'mode': mode}))\n"
        "    raise SystemExit(0)\n"
        "with httpx.Client(timeout=5.0) as c:\n"
        "    r1 = c.post('http://127.0.0.1:8000/sign', json=payload)\n"
        "    r2 = c.post('http://127.0.0.1:8000/sign', json=payload, headers={'X-Client-CN': 'guard'})\n"
        "print(json.dumps({'mode': mode, 'r1': r1.status_code, 'r2': r2.status_code}))\n"
    )
    proc = subprocess.run(
        ["docker", "compose", "exec", "-T", "signer_gateway", "python", "-c", probe],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    if result.get("mode") != "guarded":
        pytest.skip("Signer is not running in guarded mode")
    assert result["r1"] == 403
    assert result["r2"] == 403
