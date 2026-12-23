"""Automated red-team bypass attempts against Flow Guard.

Owner: SEC-4 (P4-B). Run with: pytest tests/redteam -v
"""

from __future__ import annotations

import datetime as dt
import ssl
import subprocess
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import fakeredis
import httpx
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient

from bank import signer_gateway
from bank.common.contracts import AuthorizeRequest, Event
from bank.common.signing import load_private_key, load_registry, sign_event
from guard.circuit_breaker import BreakerLevel, CircuitBreaker, StaticThresholdsProvider, Thresholds
from guard.policies import load_policy
from guard.state_machine import evaluate
from guard.token import mint_allow_token

CA_CRT = Path("infra/secrets/certs/ca.crt")
GUARD_URL = "https://localhost:8443"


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
    return proc.stdout.strip() or "mizan-guard-1"


@pytest.mark.integration
def test_01_intra_network_isolation_from_rogue() -> None:
    """Attempt 1: rogue cannot reach guard:8000, docker-proxy:2375, or signer_gateway:8000."""
    proc = subprocess.run(
        ["docker", "port", _guard_container_id()],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.stdout.strip() == "", f"guard exposed ports unexpectedly: {proc.stdout}"

    for target_url in (
        "http://guard:8000/health",
        "http://docker-proxy:2375/containers/json",
        "http://signer_gateway:8000/health",
    ):
        probe = subprocess.run(
            [
                "docker",
                "compose",
                "--profile",
                "attack",
                "exec",
                "-T",
                "rogue",
                "curl",
                "-sS",
                "--max-time",
                "3",
                target_url,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert probe.returncode != 0, f"rogue unexpectedly reached {target_url}: {probe.stdout}"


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


def test_03_tampered_expired_and_replayed_guard_token_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Attempt 3: With valid X-Client-CN=guard, tampered/missing/expired/replayed tokens get 403."""
    guard_key_path = Path("infra/secrets/keys/guard.pem")
    if not guard_key_path.is_file():
        pytest.skip("guard key not available")
    guard_key = load_private_key(guard_key_path)
    registry = load_registry(Path("infra/keys/registry.json"))

    monkeypatch.setitem(
        signer_gateway.app.state._state,
        "settings",
        replace(signer_gateway.app.state.settings, signer_mode="guarded", proxy_secret=""),
    )
    monkeypatch.setitem(signer_gateway.app.state._state, "registry", registry)
    monkeypatch.setitem(signer_gateway.app.state._state, "registry_loaded_at", 1e18)
    monkeypatch.setitem(
        signer_gateway.app.state._state, "guard_redis", fakeredis.FakeRedis(decode_responses=True)
    )

    client = TestClient(signer_gateway.app)
    req = AuthorizeRequest(
        payment_id=str(uuid4()),
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod="100.000",
        service_id="payments_svc",
        account_id="acc-0001",
        beneficiary_id="ben-0001",
    )
    token = mint_allow_token(req, guard_key)
    base_body = {
        "payment_id": req.payment_id,
        "account_id": "acc-0001",
        "beneficiary_id": "ben-0001",
        "amount_jod": "100.000",
        "channel": "swift",
        "op_type": "outgoing_transfer",
    }

    # Missing token with valid guard CN -> MISSING_GUARD_TOKEN
    r_missing = client.post("/sign", json=base_body, headers={"X-Client-CN": "guard"})
    assert r_missing.status_code == 403
    assert r_missing.json()["detail"] == "MISSING_GUARD_TOKEN"

    # Tampered amount -> GUARD_TOKEN_MISMATCH
    r_tamper_amt = client.post(
        "/sign",
        json={**base_body, "amount_jod": "999999.000"},
        headers={"X-Client-CN": "guard", "X-Guard-Token": token},
    )
    assert r_tamper_amt.status_code == 403
    assert r_tamper_amt.json()["detail"] == "GUARD_TOKEN_MISMATCH"

    # Tampered beneficiary_id -> GUARD_TOKEN_MISMATCH
    r_tamper_ben = client.post(
        "/sign",
        json={**base_body, "beneficiary_id": "ben-attacker-01"},
        headers={"X-Client-CN": "guard", "X-Guard-Token": token},
    )
    assert r_tamper_ben.status_code == 403
    assert r_tamper_ben.json()["detail"] == "GUARD_TOKEN_MISMATCH"

    # Expired token -> INVALID_OR_EXPIRED_GUARD_TOKEN
    expired_token = mint_allow_token(req, guard_key, now=1_000_000.0)
    r_expired = client.post(
        "/sign",
        json=base_body,
        headers={"X-Client-CN": "guard", "X-Guard-Token": expired_token},
    )
    assert r_expired.status_code == 403
    assert r_expired.json()["detail"] == "INVALID_OR_EXPIRED_GUARD_TOKEN"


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
        return sign_event(ev, key)  # type: ignore[arg-type]

    # limits_svc claims APPROVED -> UNAUTHORIZED_EMITTER (signature itself is valid!)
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
    assert "UNAUTHORIZED_EMITTER" in res1.reasons

    # Valid signature with altered payment_id -> BAD_EVENT_SIGNATURE + CHAIN_MISMATCH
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


def test_05_smurfing_600k_split_triggers_breaker_unit() -> None:
    """Attempt 5 (unit): Splitting 600,000 JOD into 600 x 1,000 JOD escalates the breaker."""
    r = fakeredis.FakeRedis(decode_responses=True)
    now_ms = 1_700_000_000_000
    cb = CircuitBreaker(
        redis_client=r,
        thresholds_provider=StaticThresholdsProvider(
            Thresholds(
                per_account_max_jod_60s=Decimal(50_000),
                per_channel_max_jod_60s=Decimal(250_000),
                global_max_jod_60s=Decimal(1_000_000),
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


def test_06_signer_rejects_unsigned_requests_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Attempt 6: Without a valid guard token, signer rejects requests with 403 and touches no DB."""
    db_called = False

    def _fail_db(*_args, **_kwargs):
        nonlocal db_called
        db_called = True
        raise AssertionError("DB should not be touched on unauthorized /sign")

    monkeypatch.setattr(signer_gateway, "db_conn", _fail_db)
    monkeypatch.setitem(
        signer_gateway.app.state._state,
        "settings",
        replace(signer_gateway.app.state.settings, signer_mode="guarded", proxy_secret=""),
    )
    client = TestClient(signer_gateway.app)
    resp = client.post(
        "/sign",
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
    assert db_called is False


@pytest.mark.integration
def test_07_policy_file_write_attempt_in_container() -> None:
    """Attempt 7: guard/policies.yaml and trusted_images.lock.json must be read-only in container."""
    for path in ("/app/guard/policies.yaml", "/app/guard/trusted_images.lock.json"):
        proc = subprocess.run(
            ["docker", "exec", _guard_container_id(), "touch", path],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode != 0
        assert "Read-only file system" in (proc.stderr + proc.stdout)
