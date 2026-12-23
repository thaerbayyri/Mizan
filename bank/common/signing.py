"""Ed25519 sign/verify for events and guard authorization tokens. Owner: SEC-2.

See docs/SPEC.md §4, §5.2 and docs/CONTRACTS.md §1.
"""

from __future__ import annotations

import base64
import json
import math
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from bank.common.canonical import canonical_json
from bank.common.contracts import Event

TOKEN_REQUIRED_FIELDS: frozenset[str] = frozenset(
    {
        "payment_id",
        "amount_jod",
        "channel",
        "op_type",
        "account_id",
        "beneficiary_id",
        "decision",
        "nonce",
        "exp",
    }
)


def load_private_key(path: str | Path) -> Ed25519PrivateKey:
    """Load an unencrypted PKCS8 PEM Ed25519 private key from *path*."""
    key = serialization.load_pem_private_key(Path(path).read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise TypeError(f"Key at {path} is not an Ed25519 private key")
    return key


def _decode_public_key(raw_b64: str) -> Ed25519PublicKey:
    """Decode a base64-encoded raw 32-byte Ed25519 public key."""
    raw = base64.b64decode(raw_b64, validate=True)
    return Ed25519PublicKey.from_public_bytes(raw)


def load_registry(path: str | Path) -> dict[str, Ed25519PublicKey]:
    """Load public key registry JSON mapping service_id -> Ed25519PublicKey."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("Key registry JSON must be an object")
    return {str(service_id): _decode_public_key(str(b64)) for service_id, b64 in data.items()}


def _event_payload_bytes(event: Event) -> bytes:
    """Return canonical JSON bytes of *event* excluding the ``sig`` field."""
    data = event.model_dump(mode="json", exclude={"sig"})
    return canonical_json(data)


def sign_event(event: Event, key: Ed25519PrivateKey) -> Event:
    """Return a copy of *event* with ``sig`` populated using *key*."""
    signature = key.sign(_event_payload_bytes(event))
    sig_b64 = base64.b64encode(signature).decode("ascii")
    return event.model_copy(update={"sig": sig_b64})


def verify_event(
    event: Event,
    registry: Mapping[str, Ed25519PublicKey | str],
) -> bool:
    """Verify an event's Ed25519 signature against *registry*.

    Returns ``False`` on unknown service, bad base64, invalid signature, or any
    malformed key/signature input. Never raises.
    """
    try:
        entry = registry.get(event.service_id)
        if entry is None:
            return False
        pub_key = entry if isinstance(entry, Ed25519PublicKey) else _decode_public_key(entry)
        sig = base64.b64decode(event.sig, validate=True)
        pub_key.verify(sig, _event_payload_bytes(event))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def sign_token(payload: dict[str, Any], key: Ed25519PrivateKey) -> str:
    """Sign a guard->signer authorization token payload.

    Required fields: ``payment_id``, ``amount_jod``, ``channel``, ``decision``,
    ``nonce``, ``exp``.
    """
    missing = TOKEN_REQUIRED_FIELDS - payload.keys()
    if missing:
        raise ValueError(f"Token payload missing required fields: {sorted(missing)}")
    exp = float(payload["exp"])
    if not math.isfinite(exp):
        raise ValueError("Token exp must be a finite number")
    body = canonical_json(payload)
    sig = key.sign(body)
    return f"{_b64url_encode(body)}.{_b64url_encode(sig)}"


def verify_token(
    token: str,
    public_key: Ed25519PublicKey | str,
    now: float | None = None,
) -> dict[str, Any] | None:
    """Verify a guard->signer authorization token and return its payload, or ``None``.

    Rejects malformed tokens, invalid signatures, missing required fields, and
    expired tokens (``exp < now``).
    """
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        body = _b64url_decode(parts[0])
        sig = _b64url_decode(parts[1])
        pub_key = (
            public_key
            if isinstance(public_key, Ed25519PublicKey)
            else _decode_public_key(public_key)
        )
        pub_key.verify(sig, body)
        payload = json.loads(body.decode("utf-8"))
        if not isinstance(payload, dict):
            return None
        if not TOKEN_REQUIRED_FIELDS.issubset(payload.keys()):
            return None
        exp = float(payload["exp"])
        if not math.isfinite(exp):
            return None
        current_time = time.time() if now is None else now
        if exp < current_time:
            return None
        return payload
    except (InvalidSignature, ValueError, TypeError, json.JSONDecodeError):
        return None
