"""Signer gateway (legacy mode in Phase 1). Owner: SEC-1.

See docs/SPEC.md §5.2 and P1-C.
In SIGNER_MODE=legacy, accepts any caller (models today's vulnerable bank).
In Phase 2, guarded mode plugs into ``authorize_caller(request)``.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

import psycopg
from fastapi import HTTPException, Request
from pydantic import BaseModel

from bank.common.clock import now_utc
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit, create_service_app

SERVICE_ID = "signer_gateway"
AMOUNT_RE = re.compile(r"^\d+\.\d{3}$")

app = create_service_app(SERVICE_ID, title="Flow Guard — Signer Gateway")


class SignRequest(BaseModel):
    payment_id: str
    account_id: str
    beneficiary_id: str
    amount_jod: str
    channel: str
    op_type: str


def authorize_caller(request: Request) -> None:
    """Validate caller authorization based on ``SIGNER_MODE``.

    Phase 1 implements ``legacy`` only (accepts any caller). Guarded mode mTLS
    and guard-token verification are implemented in Phase 2 (P2-D).
    """
    mode = app.state.settings.signer_mode
    if mode == "legacy":
        return
    raise HTTPException(
        status_code=403,
        detail=f"SIGNER_MODE={mode!r} requires guard authorization (not yet active in Phase 1)",
    )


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
    authorize_caller(request)
    settings = app.state.settings
    amount = _parse_amount(body.amount_jod)
    signed_at = now_utc()

    with db_conn(settings.database_url) as conn:
        try:
            with conn.cursor() as cur:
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
                cur.execute(
                    """
                    UPDATE accounts
                    SET balance_jod = balance_jod - %s
                    WHERE id = %s
                    """,
                    (f"{amount:.3f}", body.account_id),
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
def get_stats() -> dict[str, object]:
    settings = app.state.settings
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
