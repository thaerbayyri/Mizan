"""Approvals service (Checker): emits APPROVED events. Owner: SEC-4.

Intentionally does NOT enforce maker/checker itself — Flow Guard catches that
violation in Scenario 3. Unknown actors and unauthenticated callers are rejected.
"""

from __future__ import annotations

import hmac

from fastapi import HTTPException, Request
from pydantic import BaseModel

from bank.common.bus import read_chain
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit, create_service_app

SERVICE_ID = "approvals_svc"

app = create_service_app(SERVICE_ID, title="Flow Guard — Approvals Service")


def _require_bank_auth(request: Request) -> None:
    expected = app.state.settings.bank_api_token
    if not expected:
        return
    provided = request.headers.get("X-Bank-Token", "")
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="UNAUTHORIZED_BANK_CALLER")


class ApproveRequest(BaseModel):
    actor_id: str


@app.post("/payments/{payment_id}/approve")
def approve_payment(payment_id: str, body: ApproveRequest, request: Request) -> dict[str, str]:
    _require_bank_auth(request)
    settings = app.state.settings
    chain = read_chain(app.state.redis, payment_id)
    if not chain:
        raise HTTPException(status_code=404, detail="Payment chain not found")

    with db_conn(settings.database_url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT id, role FROM employees WHERE id = %s", (body.actor_id,))
        employee = cur.fetchone()
        if employee is None:
            raise HTTPException(status_code=403, detail="Unknown actor_id")

    head = chain[0]
    event = build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=payment_id,
        event_type="APPROVED",
        service_id=SERVICE_ID,
        actor_id=body.actor_id,
        op_type=head.op_type,
        channel=head.channel,
        amount_jod=head.amount_jod,
        beneficiary_id=head.beneficiary_id,
        account_id=head.account_id,
    )
    return {"payment_id": payment_id, "event_id": event.event_id, "status": "APPROVED"}
