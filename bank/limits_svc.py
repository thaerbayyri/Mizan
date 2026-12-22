"""Limits service: checks account daily limits and emits LIMIT_CHECKED. Owner: SEC-4."""

from __future__ import annotations

from decimal import Decimal

from fastapi import HTTPException

from bank.common.bus import read_chain
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit, create_service_app

SERVICE_ID = "limits_svc"

app = create_service_app(SERVICE_ID, title="Flow Guard — Limits Service")


@app.post("/payments/{payment_id}/check-limits")
def check_limits(payment_id: str) -> dict[str, str]:
    settings = app.state.settings
    chain = read_chain(app.state.redis, payment_id)
    if not chain:
        raise HTTPException(status_code=404, detail="Payment chain not found")

    head = chain[0]
    amount = Decimal(head.amount_jod)

    with db_conn(settings.database_url) as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT daily_limit_jod, balance_jod FROM accounts WHERE id = %s",
            (head.account_id,),
        )
        account = cur.fetchone()
        if account is None:
            raise HTTPException(status_code=404, detail="Account not found")
        daily_limit = Decimal(str(account["daily_limit_jod"]))
        if amount > daily_limit:
            raise HTTPException(
                status_code=409,
                detail=f"Amount {amount:.3f} exceeds daily limit {daily_limit:.3f}",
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
