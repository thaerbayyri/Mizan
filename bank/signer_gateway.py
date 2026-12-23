"""Signer gateway (guarded by default; legacy opt-in for baseline demo). Owner: SEC-1.

See docs/SPEC.md §5.2, P1-C, and P2-D.
"""

from __future__ import annotations

import hmac
import math
import re
import time
from decimal import Decimal, InvalidOperation

import psycopg
from fastapi import HTTPException, Request
from pydantic import BaseModel

from bank.common.bus import create_redis
from bank.common.clock import now_utc
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit, create_service_app
from bank.common.signing import load_registry, verify_token

SERVICE_ID = "signer_gateway"
AMOUNT_RE = re.compile(r"^\d+\.\d{3}$")
MAX_TOKEN_TTL_S = 30.0
NONCE_TTL_S = 60
REGISTRY_TTL_S = 60.0

app = create_service_app(SERVICE_ID, title="Flow Guard — Signer Gateway")
app.state.guard_redis = create_redis(app.state.settings.guard_redis_url)


class SignRequest(BaseModel):
    payment_id: str
    account_id: str
    beneficiary_id: str
    amount_jod: str
    channel: str
    op_type: str


def _get_guard_public_key() -> object:
    now = time.monotonic()
    registry = getattr(app.state, "registry", None)
    loaded_at = float(getattr(app.state, "registry_loaded_at", 0.0))
    if not registry or "guard" not in registry or (now - loaded_at) > REGISTRY_TTL_S:
        try:
            registry = load_registry(app.state.settings.registry_path)
            app.state.registry = registry
            app.state.registry_loaded_at = now
        except Exception as exc:
            raise HTTPException(status_code=403, detail="REGISTRY_UNAVAILABLE") from exc

    guard_pub = registry.get("guard")
    if guard_pub is None:
        raise HTTPException(status_code=403, detail="GUARD_KEY_MISSING")
    return guard_pub


def authorize_caller(request: Request, body: SignRequest | None = None) -> str | None:
    """Validate caller authorization based on ``SIGNER_MODE``.

    Returns the token ``nonce`` (to be claimed in Redis) in ``guarded`` mode, or
    ``None`` in ``legacy`` mode.
    """
    settings = app.state.settings
    mode = settings.signer_mode
    if mode == "legacy":
        return None

    if mode != "guarded":
        raise HTTPException(status_code=403, detail=f"Unknown SIGNER_MODE={mode!r}")

    if settings.proxy_secret:
        provided_secret = request.headers.get("X-Proxy-Secret", "")
        if not provided_secret or not hmac.compare_digest(provided_secret, settings.proxy_secret):
            raise HTTPException(status_code=403, detail="INVALID_PROXY_SECRET")

    client_cn = request.headers.get("X-Client-CN")
    if client_cn != "guard":
        raise HTTPException(status_code=403, detail="UNTRUSTED_CALLER_CN")

    token = request.headers.get("X-Guard-Token")
    if not token:
        raise HTTPException(status_code=403, detail="MISSING_GUARD_TOKEN")

    guard_pub = _get_guard_public_key()
    now = time.time()
    payload = verify_token(token, guard_pub, now=now)  # type: ignore[arg-type]
    if payload is None:
        raise HTTPException(status_code=403, detail="INVALID_OR_EXPIRED_GUARD_TOKEN")

    if payload.get("decision") != "ALLOW":
        raise HTTPException(status_code=403, detail="GUARD_TOKEN_NOT_ALLOW")

    try:
        exp = float(payload["exp"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=403, detail="INVALID_OR_EXPIRED_GUARD_TOKEN") from exc
    if not math.isfinite(exp) or (exp - now) > MAX_TOKEN_TTL_S:
        raise HTTPException(status_code=403, detail="GUARD_TOKEN_TTL_EXCEEDED")

    if body is not None and (
        payload.get("payment_id") != body.payment_id
        or payload.get("account_id") != body.account_id
        or payload.get("beneficiary_id") != body.beneficiary_id
        or payload.get("op_type") != body.op_type
        or payload.get("amount_jod") != body.amount_jod
        or payload.get("channel") != body.channel
    ):
        raise HTTPException(status_code=403, detail="GUARD_TOKEN_MISMATCH")

    nonce = str(payload["nonce"])
    nonce_redis = getattr(app.state, "guard_redis", app.state.redis)
    claimed = nonce_redis.set(f"signer:nonce:{nonce}", "1", nx=True, ex=NONCE_TTL_S)
    if not claimed:
        raise HTTPException(status_code=403, detail="GUARD_TOKEN_REPLAY")
    return nonce


def _parse_amount(amount_jod: str) -> Decimal:
    if not AMOUNT_RE.match(amount_jod):
        raise HTTPException(status_code=422, detail="amount_jod must have exactly 3 decimals")
    try:
        amount = Decimal(amount_jod)
    except InvalidOperation as exc:
        raise HTTPException(status_code=422, detail="Invalid amount_jod") from exc
    if amount <= 0:
        raise HTTPException(status_code=422, detail="amount_jod must be positive")
    return amount


@app.post("/sign")
def sign_payment(body: SignRequest, request: Request) -> dict[str, str]:
    authorize_caller(request, body)
    settings = app.state.settings
    amount = _parse_amount(body.amount_jod)
    signed_at = now_utc()

    with db_conn(settings.database_url) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE accounts
                    SET balance_jod = balance_jod - %s
                    WHERE id = %s AND balance_jod >= %s
                    """,
                    (f"{amount:.3f}", body.account_id, f"{amount:.3f}"),
                )
                if cur.rowcount != 1:
                    conn.rollback()
                    raise HTTPException(
                        status_code=409,
                        detail="Account not found or insufficient balance",
                    )
                cur.execute(
                    """
                    INSERT INTO ledger
                        (payment_id, debit_account, credit_beneficiary, amount_jod,
                         channel, signed_at, mode)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        body.payment_id,
                        body.account_id,
                        body.beneficiary_id,
                        f"{amount:.3f}",
                        body.channel,
                        signed_at,
                        settings.signer_mode,
                    ),
                )
            conn.commit()
        except psycopg.errors.UniqueViolation as exc:
            conn.rollback()
            raise HTTPException(
                status_code=409, detail="Payment already signed and settled"
            ) from exc

    build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=body.payment_id,
        event_type="SIGNED",
        service_id=SERVICE_ID,
        actor_id=SERVICE_ID,
        op_type=body.op_type,
        channel=body.channel,
        amount_jod=body.amount_jod,
        beneficiary_id=body.beneficiary_id,
        account_id=body.account_id,
    )
    build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=body.payment_id,
        event_type="SETTLED",
        service_id=SERVICE_ID,
        actor_id=SERVICE_ID,
        op_type=body.op_type,
        channel=body.channel,
        amount_jod=body.amount_jod,
        beneficiary_id=body.beneficiary_id,
        account_id=body.account_id,
    )
    return {
        "payment_id": body.payment_id,
        "status": "SETTLED",
        "mode": settings.signer_mode,
    }


@app.get("/stats")
def get_stats(request: Request) -> dict[str, object]:
    settings = app.state.settings
    if settings.signer_mode == "guarded" and settings.proxy_secret:
        provided = request.headers.get("X-Proxy-Secret", "")
        if not provided or not hmac.compare_digest(provided, settings.proxy_secret):
            raise HTTPException(status_code=403, detail="INVALID_PROXY_SECRET")

    with db_conn(settings.database_url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
                SELECT
                    COUNT(*)::int AS settled_count,
                    COALESCE(SUM(l.amount_jod), 0)::numeric(18,3) AS total_settled_jod,
                    COALESCE(
                        SUM(CASE WHEN b.is_attacker THEN l.amount_jod ELSE 0 END),
                        0
                    )::numeric(18,3) AS loss_jod
                FROM ledger l
                LEFT JOIN beneficiaries b ON b.id = l.credit_beneficiary
                """
        )
        row = cur.fetchone()
    return {
        "mode": settings.signer_mode,
        "settled_count": int(row["settled_count"]) if row else 0,
        "total_settled_jod": f"{Decimal(str(row['total_settled_jod'])):.3f}" if row else "0.000",
        "loss_jod": f"{Decimal(str(row['loss_jod'])):.3f}" if row else "0.000",
    }
