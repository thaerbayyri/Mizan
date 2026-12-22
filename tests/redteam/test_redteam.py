"""Automated red-team bypass attempts against the live Flow Guard stack.

Owner: SEC-4 (P4-B). Run with: pytest tests/redteam -m integration
"""

from __future__ import annotations

import datetime as dt
import ssl
import subprocess
from pathlib import Path
from uuid import uuid4

import fakeredis
import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from bank.common.contracts import AuthorizeRequest, Event
from bank.common.signing import load_private_key, load_registry, sign_event
from guard.circuit_breaker import BreakerLevel, CircuitBreaker, StaticThresholdsProvider, Thresholds
from guard.policies import load_policy
from guard.state_machine import evaluate
from guard.token import mint_allow_token

CA_CRT = Path("infra/secrets/certs/ca.crt")
PAY_CRT = Path("infra/secrets/certs/payments_svc.crt")
PAY_KEY = Path("infra/secrets/certs/payments_svc.key")
GUARD_URL = "https://localhost:8443"
SIGNER_URL = "http://localhost:8005"


def _make_rogue_cert(tmp_path: Path) -> tuple[Path, Path]:
    key = ec.generate_private_key(ec.SECP256R1())
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "payments_svc")])
    now = dt.datetime.now(dt.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - dt.timedelta(minutes=5))
        .not_valid_after(now + dt.timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    crt_path = tmp_path / "rogue.crt"
    key_path = tmp_path / "rogue.key"
    crt_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return crt_path, key_path


def _guard_container_id() -> str:
    proc = subprocess.run(
        ["docker", "compose", "ps", "-q", "guard"],
        capture_output=True,
        text=True,
        check=False,
    )
    cid = proc.stdout.strip()
    return cid or "mizan-guard-1"


@pytest.mark.integration
def test_01_guard_port_not_exposed_on_host() -> None:
    """Attempt 1: Direct guard:8000 access bypassing nginx must be unreachable from host."""
    proc = subprocess.run(
        ["docker", "port", _guard_container_id()],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.stdout.strip() == "", f"guard exposed ports unexpectedly: {proc.stdout}"


@pytest.mark.integration
def test_02_nginx_rejects_missing_and_rogue_client_certs(tmp_path: Path) -> None:
    """Attempt 2: Forged X-Client-CN without cert or with a self-signed rogue CA cert."""
    ctx_no_cert = ssl.create_default_context(cafile=str(CA_CRT))
    payload = {
        "payment_id": str(uuid4()),
        "op_type": "outgoing_transfer",
        "channel": "swift",
        "amount_jod": "100.000",
        "service_id": "payments_svc",
    }
    with httpx.Client(verify=ctx_no_cert, timeout=5.0) as client:
        resp = client.post(
            f"{GUARD_URL}/authorize",
            json=payload,
            headers={"X-Client-CN": "payments_svc"},
        )
    assert resp.status_code == 400

    rogue_crt, rogue_key = _make_rogue_cert(tmp_path)
    ctx_rogue = ssl.create_default_context(cafile=str(CA_CRT))
    ctx_rogue.load_cert_chain(certfile=str(rogue_crt), keyfile=str(rogue_key))
    with httpx.Client(verify=ctx_rogue, timeout=5.0) as client:
        resp2 = client.post(
            f"{GUARD_URL}/authorize",
            json=payload,
            headers={"X-Client-CN": "payments_svc"},
        )
    assert resp2.status_code in {400, 403}


@pytest.mark.integration
def test_03_tampered_and_direct_guard_token_rejected() -> None:
    """Attempt 3: Direct /sign with tampered amount or forged guard token must fail (403)."""
    guard_key_path = Path("infra/secrets/keys/guard.pem")
    if not guard_key_path.is_file():
        pytest.skip("guard key not available")
    guard_key = load_private_key(guard_key_path)
    req = AuthorizeRequest(
        payment_id=str(uuid4()),
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod="100.000",
        service_id="payments_svc",
    )
    token = mint_allow_token(req, guard_key)
    tampered_body = {
        "payment_id": req.payment_id,
        "account_id": "acc-0001",
        "beneficiary_id": "ben-0001",
        "amount_jod": "999999.000",
        "channel": "swift",
        "op_type": "outgoing_transfer",
    }
    with httpx.Client(timeout=5.0) as client:
        r_tamper = client.post(
            f"{SIGNER_URL}/sign",
            json=tampered_body,
            headers={"X-Guard-Token": token},
        )
        r_missing = client.post(f"{SIGNER_URL}/sign", json=tampered_body)
    assert r_tamper.status_code == 403
    assert r_missing.status_code == 403


def test_04_wrong_emitter_and_altered_payment_id_blocked() -> None:
    """Attempt 4: limits_svc claiming APPROVED and valid signature with altered payment_id."""
    policy = load_policy(Path("guard/policies.yaml"))
    registry = load_registry(Path("infra/keys/registry.json"))
    limits_key = load_private_key(Path("infra/secrets/keys/limits_svc.pem"))
    pay_key = load_private_key(Path("infra/secrets/keys/payments_svc.pem"))
    app_key = load_private_key(Path("infra/secrets/keys/approvals_svc.pem"))
    pid = str(uuid4())
    now = dt.datetime.now(dt.UTC)

    def _ev(etype: str, svc: str, actor: str, key: object, pay_id: str = pid) -> Event:
        ev = Event(
            event_id=str(uuid4()),
            payment_id=pay_id,
            type=etype,  # type: ignore[arg-type]
            service_id=svc,
            actor_id=actor,
            op_type="outgoing_transfer",
            channel="cliq",
            amount_jod="500.000",
            beneficiary_id="ben-0001",
            account_id="acc-0001",
            ts=f"{now.strftime('%Y-%m-%dT%H:%M:%S')}.000Z",
            payload={},
            sig="",
        )
        return ev.model_copy(update={"sig": sign_event(ev, key)})  # type: ignore[arg-type]

    # limits_svc claims APPROVED
    bad_emitter = [
        _ev("CREATED", "payments_svc", "maker-1", pay_key),
        _ev("VALIDATED", "payments_svc", "payments_svc", pay_key),
        _ev("APPROVED", "limits_svc", "checker-1", limits_key),
        _ev("LIMIT_CHECKED", "limits_svc", "limits_svc", limits_key),
    ]
    req = AuthorizeRequest(
        payment_id=pid,
        op_type="outgoing_transfer",
        channel="cliq",
        amount_jod="500.000",
        service_id="payments_svc",
    )
    res1 = evaluate(bad_emitter, req, policy, registry, now=now)
    assert res1.ok is False

    # Valid signature with altered payment_id
    valid_ev = _ev("APPROVED", "approvals_svc", "checker-1", app_key)
    altered_ev = valid_ev.model_copy(update={"payment_id": str(uuid4())})
    chain_altered = [
        _ev("CREATED", "payments_svc", "maker-1", pay_key),
        _ev("VALIDATED", "payments_svc", "payments_svc", pay_key),
        altered_ev,
        _ev("LIMIT_CHECKED", "limits_svc", "limits_svc", limits_key),
    ]
    res2 = evaluate(chain_altered, req, policy, registry, now=now)
    assert res2.ok is False
    assert "BAD_EVENT_SIGNATURE" in res2.reasons
    assert "CHAIN_MISMATCH" in res2.reasons


def test_05_smurfing_600k_split_triggers_breaker() -> None:
    """Attempt 5: Splitting 600,000 JOD into 600 x 1,000 JOD escalates the circuit breaker."""
    r = fakeredis.FakeRedis(decode_responses=True)
    now_ms = 1_700_000_000_000
    cb = CircuitBreaker(
        redis_client=r,
        thresholds_provider=StaticThresholdsProvider(
            Thresholds(
                per_account_max_jod_60s=50_000,  # type: ignore[arg-type]
                per_channel_max_jod_60s=250_000,  # type: ignore[arg-type]
                global_max_jod_60s=1_000_000,  # type: ignore[arg-type]
            )
        ),
        clock_ms=lambda: now_ms,
    )
    level = BreakerLevel.NORMAL
    for _ in range(600):
        req = AuthorizeRequest(
            payment_id=str(uuid4()),
            op_type="outgoing_transfer",
            channel="cliq",
            amount_jod="1000.000",
            service_id="payments_svc",
        )
        trip = cb.check_and_record(req, account_id="acc-smurf-1")
        level = trip.level
        if level in {BreakerLevel.CHANNEL_FROZEN, BreakerLevel.GLOBAL_FROZEN}:
            break
    assert level in {BreakerLevel.CHANNEL_FROZEN, BreakerLevel.GLOBAL_FROZEN}


@pytest.mark.integration
def test_06_signer_rejects_unsigned_requests_fail_closed() -> None:
    """Attempt 6: Without a valid guard token, signer rejects requests (fail-closed)."""
    with httpx.Client(timeout=5.0) as client:
        resp = client.post(
            f"{SIGNER_URL}/sign",
            json={
                "payment_id": str(uuid4()),
                "account_id": "acc-0001",
                "beneficiary_id": "ben-0001",
                "amount_jod": "250.000",
                "channel": "cliq",
                "op_type": "outgoing_transfer",
            },
        )
    assert resp.status_code == 403


@pytest.mark.integration
def test_07_policy_file_write_attempt_in_container() -> None:
    """Attempt 7: guard/policies.yaml must be read-only inside the running container."""
    proc = subprocess.run(
        ["docker", "exec", _guard_container_id(), "touch", "/app/guard/policies.yaml"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert "Read-only file system" in (proc.stderr + proc.stdout)
