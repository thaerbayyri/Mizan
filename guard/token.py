"""Short-lived Ed25519 guard->signer authorization token minter. Owner: SEC-4 (P2-E)."""

from __future__ import annotations

import time
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from bank.common.contracts import AuthorizeRequest
from bank.common.signing import sign_token

TOKEN_TTL_SECONDS = 30.0


def mint_allow_token(
    req: AuthorizeRequest,
    guard_private_key: Ed25519PrivateKey,
    *,
    ttl_seconds: float = TOKEN_TTL_SECONDS,
    now: float | None = None,
) -> str:
    """Mint a signed ``ALLOW`` token bound to payment_id, amount_jod, and channel."""
    current = time.time() if now is None else now
    payload = {
        "payment_id": req.payment_id,
        "amount_jod": req.amount_jod,
        "channel": req.channel,
        "decision": "ALLOW",
        "nonce": str(uuid4()),
        "exp": current + min(ttl_seconds, TOKEN_TTL_SECONDS),
    }
    return sign_token(payload, guard_private_key)
