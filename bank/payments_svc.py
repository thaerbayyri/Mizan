"""Payments service (Maker): creates, validates, and submits payments. Owner: SEC-4.

See docs/SPEC.md §5.1.
"""

from __future__ import annotations

import hmac
import re
import uuid
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException, Request
from pydantic import BaseModel

from bank.common.bus import read_chain
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit, create_mtls_client, create_service_app

SERVICE_ID = "payments_svc"
ALLOWED_CHANNELS = frozenset({"swift", "rtgs", "cliq"})
IBAN_RE = re.compile(r"^JO[0-9]{2}[A-Z]{4}[0-9]{22}$")

app = create_service_app(SERVICE_ID, title="Flow Guard — Payments Service")


def _require_bank_auth(request: Request) -> None:
    expected = app.state.settings.bank_api_token
    if not expected:
        return
    provided = request.headers.get("X-Bank-Token", "")
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=401, detail="UNAUTHORIZED_BANK_CALLER")


def _get_mtls_client():
    client = getattr(app.state, "mtls_client", None)
    if client is None:
        client = create_mtls_client(app.state.settings)
        app.state.mtls_client = client
    return client


class CreatePaymentRequest(BaseModel):
    account_id: str
    beneficiary_id: str
    amount_jod: str
    channel: str
    actor_id: str


def _parse_positive_amount(amount_jod: str) -> Decimal:
    try:
        amount = Decimal(amount_jod)
    except InvalidOperation as exc:
        raise HTTPException(status_code=422, detail="Invalid amount_jod") from exc
    if amount <= 0:
        raise HTTPException(status_code=422, detail="amount_jod must be positive")
    if not re.match(r"^\d+\.\d{3}$", amount_jod):
        raise HTTPException(status_code=422, detail="amount_jod must have exactly 3 decimals")
    return amount


@app.post("/payments")
def create_payment(body: CreatePaymentRequest, request: Request) -> dict[str, str]:
    _require_bank_auth(request)
    settings = app.state.settings
    amount = _parse_positive_amount(body.amount_jod)

    # Validate channel, actor, account, and beneficiary BEFORE emitting CREATED.
    if body.channel not in ALLOWED_CHANNELS:
        raise HTTPException(status_code=422, detail=f"Channel {body.channel!r} not allowed")

    with db_conn(settings.database_url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM employees WHERE id = %s", (body.actor_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=403, detail="Unknown actor_id")

        cur.execute("SELECT id, balance_jod FROM accounts WHERE id = %s", (body.account_id,))
        account = cur.fetchone()
        if account is None:
            raise HTTPException(status_code=422, detail="Account not found")

        cur.execute("SELECT id, iban FROM beneficiaries WHERE id = %s", (body.beneficiary_id,))
        beneficiary = cur.fetchone()
        if beneficiary is None:
            raise HTTPException(status_code=422, detail="Beneficiary not found")
        if not IBAN_RE.match(str(beneficiary["iban"])):
            raise HTTPException(status_code=422, detail="Beneficiary IBAN invalid")

    payment_id = str(uuid.uuid4())
    trace_id = str(uuid.uuid4())

    build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=payment_id,
        event_type="CREATED",
        service_id=SERVICE_ID,
        actor_id=body.actor_id,
        op_type="outgoing_transfer",
        channel=body.channel,
        amount_jod=body.amount_jod,
        beneficiary_id=body.beneficiary_id,
        account_id=body.account_id,
    )
    build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=payment_id,
        event_type="VALIDATED",
        service_id=SERVICE_ID,
        actor_id=SERVICE_ID,
        op_type="outgoing_transfer",
        channel=body.channel,
        amount_jod=body.amount_jod,
        beneficiary_id=body.beneficiary_id,
        account_id=body.account_id,
        payload={"validated_amount": f"{amount:.3f}"},
    )
    app.state.logger.info(
        "payment created and validated",
        extra={"payment_id": payment_id, "trace_id": trace_id},
    )
    return {"payment_id": payment_id, "status": "VALIDATED"}


@app.post("/payments/{payment_id}/submit")
def submit_payment(payment_id: str, request: Request) -> dict:
    _require_bank_auth(request)
    settings = app.state.settings
    chain = read_chain(app.state.redis, payment_id)
    if not chain:
        raise HTTPException(status_code=404, detail="Payment chain not found")
    if not any(e.type == "LIMIT_CHECKED" for e in chain):
        raise HTTPException(status_code=409, detail="Payment has not passed LIMIT_CHECKED")

    head = chain[0]
    client = _get_mtls_client()
    if settings.signer_mode == "guarded":
        resp = client.post(
            f"{settings.guard_url}/authorize",
            json={
                "payment_id": payment_id,
                "op_type": head.op_type,
                "channel": head.channel,
                "amount_jod": head.amount_jod,
                "service_id": SERVICE_ID,
                "account_id": head.account_id,
                "beneficiary_id": head.beneficiary_id,
            },
        )
    else:
        resp = client.post(
            f"{settings.signer_url}/sign",
            json={
                "payment_id": payment_id,
                "account_id": head.account_id,
                "beneficiary_id": head.beneficiary_id,
                "amount_jod": head.amount_jod,
                "channel": head.channel,
                "op_type": head.op_type,
            },
        )

    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)
    return resp.json()
