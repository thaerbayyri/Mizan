"""Limits service: checks account daily limits & balance and emits LIMIT_CHECKED. Owner: SEC-4."""

from __future__ import annotations

import hmac
from decimal import Decimal

from fastapi import HTTPException, Request

from bank.common.bus import read_chain
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit, create_service_app

SERVICE_ID = "limits_svc"

app = create_service_app(SERVICE_ID, title="Flow Guard — Limits Service")


def _require_bank_auth(request: Request) -> None:
    expected = app.state.settings.bank_api_token
    if not expected:
        return
    provided = request.headers.get("X-Bank-Token", "")
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="UNAUTHORIZED_BANK_CALLER")


@app.post("/payments/{payment_id}/check-limits")
def check_limits(payment_id: str, request: Request) -> dict[str, str]:
    _require_bank_auth(request)
    settings = app.state.settings
    chain = read_chain(app.state.redis, payment_id)
    if not chain:
        raise HTTPException(status_code=404, detail="Payment chain not found")

    head = chain[0]
    amount = Decimal(head.amount_jod)

    with db_conn(settings.database_url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT daily_limit_jod, balance_jod FROM accounts WHERE id = %s",
            (head.account_id,),
        )
        account = cur.fetchone()
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        daily_limit = Decimal(str(account["daily_limit_jod"]))
        balance = Decimal(str(account["balance_jod"]))

        cur.execute(
            """
            SELECT COALESCE(SUM(amount_jod), 0)::numeric(18,3) AS spent_today
            FROM ledger
            WHERE debit_account = %s AND signed_at >= DATE_TRUNC('day', NOW() AT TIME ZONE 'UTC')
            """,
            (head.account_id,),
        )
        spent_row = cur.fetchone()
        spent_today = Decimal(str(spent_row["spent_today"])) if spent_row else Decimal(0)

        if spent_today + amount > daily_limit:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Cumulative daily outflow {spent_today + amount:.3f} "
                    f"exceeds daily limit {daily_limit:.3f}"
                ),
            )
        if amount > balance:
            raise HTTPException(
                status_code=409,
                detail=f"Amount {amount:.3f} exceeds account balance {balance:.3f}",
            )

    event = build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=payment_id,
        event_type="LIMIT_CHECKED",
        service_id=SERVICE_ID,
        actor_id=SERVICE_ID,
        op_type=head.op_type,
        channel=head.channel,
        amount_jod=head.amount_jod,
        beneficiary_id=head.beneficiary_id,
        account_id=head.account_id,
    )
    return {"payment_id": payment_id, "event_id": event.event_id, "status": "LIMIT_CHECKED"}
