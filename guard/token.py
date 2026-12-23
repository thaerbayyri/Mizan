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
    account_id: str | None = None,
    beneficiary_id: str | None = None,
    ttl_seconds: float = TOKEN_TTL_SECONDS,
    now: float | None = None,
) -> str:
    """Mint a signed ``ALLOW`` token bound to payment, account, beneficiary, op, amount, and channel."""
    current = time.time() if now is None else now
    resolved_account = account_id or req.account_id or ""
    resolved_beneficiary = beneficiary_id or req.beneficiary_id or ""
    if not resolved_account or not resolved_beneficiary:
        raise ValueError("account_id and beneficiary_id are required to mint an ALLOW token")
    payload = {
        "payment_id": req.payment_id,
        "account_id": resolved_account,
        "beneficiary_id": resolved_beneficiary,
        "op_type": req.op_type,
        "amount_jod": req.amount_jod,
        "channel": req.channel,
        "decision": "ALLOW",
        "nonce": str(uuid4()),
        "exp": current + min(ttl_seconds, TOKEN_TTL_SECONDS),
    }
    return sign_token(payload, guard_private_key)
