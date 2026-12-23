"""Unit tests for canonical JSON, Ed25519 key generation, and event/token signing."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from bank.common.canonical import canonical_json
from bank.common.contracts import Event
from bank.common.signing import (
    load_private_key,
    load_registry,
    sign_event,
    sign_token,
    verify_event,
    verify_token,
)
from infra.keys.gen_keys import SERVICES, generate_keys


def _sample_event() -> Event:
    return Event(
        event_id="5f0c8d2e-6a41-4c1e-9b7a-0d3f1e2a4b11",
        payment_id="a3c1f7b2-91d4-4e0a-8f55-2b6c7d8e9f01",
        type="APPROVED",
        service_id="approvals_svc",
        actor_id="emp-0142",
        op_type="outgoing_transfer",
        channel="swift",
        amount_jod="12500.000",
        beneficiary_id="ben-00031",
        account_id="acc-01022",
        ts="2026-11-17T10:21:04.123Z",
        payload={"note": "تحويل معتمد"},
        sig="",
    )


def _sample_token_payload(exp: float = 1_800_000_030.0) -> dict[str, object]:
    return {
        "payment_id": "a3c1f7b2-91d4-4e0a-8f55-2b6c7d8e9f01",
        "account_id": "acc-01022",
        "beneficiary_id": "ben-00031",
        "op_type": "outgoing_transfer",
        "amount_jod": "12500.000",
        "channel": "swift",
        "decision": "ALLOW",
        "nonce": "n-123456",
        "exp": exp,
    }


def test_canonical_json_key_order_and_arabic() -> None:
    a = {"b": "مرحبا", "a": Decimal("12.5"), "c": {"z": 1, "a": 2}}
    b = {"c": {"a": 2, "z": 1}, "a": Decimal("12.500"), "b": "مرحبا"}
    raw_a = canonical_json(a)
    raw_b = canonical_json(b)
    assert raw_a == raw_b
    decoded = raw_a.decode("utf-8")
    assert decoded == '{"a":"12.500","b":"مرحبا","c":{"a":2,"z":1}}'
    assert "\\u" not in decoded


def test_canonical_json_rejects_float_amount() -> None:
    with pytest.raises(TypeError, match="amount_jod"):
        canonical_json({"amount_jod": 12.5})


def test_gen_keys_idempotent_and_force_rotates(tmp_path: Path) -> None:
    keys_dir = tmp_path / "secrets" / "keys"
    reg_path = tmp_path / "keys" / "registry.json"

    reg1 = generate_keys(keys_dir, reg_path)
    assert set(reg1.keys()) == set(SERVICES)
    assert (keys_dir / "stolen" / "payments_svc.pem").exists()
    assert (keys_dir / "payments_svc.pem").read_bytes() == (
        keys_dir / "stolen" / "payments_svc.pem"
    ).read_bytes()

    # Idempotent: keys do not change without --force.
    reg2 = generate_keys(keys_dir, reg_path)
    assert reg1 == reg2

    # Force rotates keys and updates stolen copy.
    reg3 = generate_keys(keys_dir, reg_path, force=True)
    assert reg3["payments_svc"] != reg1["payments_svc"]
    assert (keys_dir / "payments_svc.pem").read_bytes() == (
        keys_dir / "stolen" / "payments_svc.pem"
    ).read_bytes()

    loaded = json.loads(reg_path.read_text(encoding="utf-8"))
    assert loaded == reg3


def test_event_sign_and_verify_round_trip(tmp_path: Path) -> None:
    keys_dir = tmp_path / "keys"
    reg_path = tmp_path / "registry.json"
    generate_keys(keys_dir, reg_path)

    registry = load_registry(reg_path)
    key = load_private_key(keys_dir / "approvals_svc.pem")

    signed = sign_event(_sample_event(), key)
    assert signed.sig
    assert verify_event(signed, registry) is True


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("amount_jod", "12500.001"),
        ("actor_id", "emp-9999"),
        ("type", "VALIDATED"),
        ("ts", "2026-11-17T10:21:04.124Z"),
    ],
)
def test_modifying_single_field_breaks_verification(tmp_path: Path, field: str, value: str) -> None:
    keys_dir = tmp_path / "keys"
    reg_path = tmp_path / "registry.json"
    generate_keys(keys_dir, reg_path)

    registry = load_registry(reg_path)
    key = load_private_key(keys_dir / "approvals_svc.pem")
    signed = sign_event(_sample_event(), key)

    tampered = signed.model_copy(update={field: value})
    assert verify_event(tampered, registry) is False


def test_wrong_key_unknown_service_and_bad_sig(tmp_path: Path) -> None:
    keys_dir = tmp_path / "keys"
    reg_path = tmp_path / "registry.json"
    generate_keys(keys_dir, reg_path)

    registry = load_registry(reg_path)
    wrong_key = load_private_key(keys_dir / "payments_svc.pem")
    signed = sign_event(_sample_event(), wrong_key)
    assert verify_event(signed, registry) is False

    unknown_svc = signed.model_copy(update={"service_id": "rogue_svc"})
    assert verify_event(unknown_svc, registry) is False

    bad_b64 = signed.model_copy(update={"sig": "!!!not-base64!!!"})
    assert verify_event(bad_b64, registry) is False


def test_token_sign_verify_and_expiry(tmp_path: Path) -> None:
    keys_dir = tmp_path / "keys"
    reg_path = tmp_path / "registry.json"
    generate_keys(keys_dir, reg_path)

    registry = load_registry(reg_path)
    guard_key = load_private_key(keys_dir / "guard.pem")
    guard_pub = registry["guard"]

    payload = _sample_token_payload(exp=1_800_000_030.0)
    token = sign_token(payload, guard_key)

    assert verify_token(token, guard_pub, now=1_800_000_000.0) == payload
    assert verify_token(token, guard_pub, now=1_800_000_030.0) == payload
    assert verify_token(token, guard_pub, now=1_800_000_030.1) is None
    assert verify_token(token, registry["payments_svc"], now=1_800_000_000.0) is None
    assert verify_token("malformed", guard_pub, now=1_800_000_000.0) is None

    with pytest.raises(ValueError, match="missing required fields"):
        sign_token({"payment_id": "x"}, guard_key)

    with pytest.raises(ValueError, match="finite"):
        sign_token(_sample_token_payload(exp=float("nan")), guard_key)
