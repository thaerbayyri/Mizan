"""Payroll service: salary_batch workflow reusing bank/common. Owner: SEC-2.

See docs/SPEC.md §5.1 and P1-B.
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

SERVICE_ID = "payroll_svc"
OP_TYPE = "salary_batch"
CHANNEL = "payroll"
AMOUNT_RE = re.compile(r"^\d+\.\d{3}$")

app = create_service_app(SERVICE_ID, title="Flow Guard — Payroll Service")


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


class SalaryBatchRequest(BaseModel):
    account_id: str
    total_jod: str
    employees_count: int
    actor_id: str
    beneficiary_id: str = "ben-payroll-pool"


def _validate_total(total_jod: str) -> Decimal:
    if not AMOUNT_RE.match(total_jod):
        raise HTTPException(status_code=422, detail="total_jod must have exactly 3 decimals")
    try:
        amount = Decimal(total_jod)
    except InvalidOperation as exc:
        raise HTTPException(status_code=422, detail="Invalid total_jod") from exc
    if amount <= 0:
        raise HTTPException(status_code=422, detail="total_jod must be positive")
    return amount


@app.post("/salary-batches")
def create_salary_batch(body: SalaryBatchRequest, request: Request) -> dict[str, str]:
    _require_bank_auth(request)
    settings = app.state.settings
    amount = _validate_total(body.total_jod)
    if body.employees_count <= 0:
        raise HTTPException(status_code=422, detail="employees_count must be positive")

    # Validate actor, account, and beneficiary BEFORE emitting CREATED.
    with db_conn(settings.database_url, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM employees WHERE id = %s", (body.actor_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=403, detail="Unknown actor_id")

        cur.execute("SELECT id FROM accounts WHERE id = %s", (body.account_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=422, detail="Account not found")

        cur.execute("SELECT id FROM beneficiaries WHERE id = %s", (body.beneficiary_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=422, detail="Beneficiary not found")

    payment_id = str(uuid.uuid4())
    payload = {"employees_count": body.employees_count}

    build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=payment_id,
        event_type="CREATED",
        service_id=SERVICE_ID,
        actor_id=body.actor_id,
        op_type=OP_TYPE,
        channel=CHANNEL,
        amount_jod=body.total_jod,
        beneficiary_id=body.beneficiary_id,
        account_id=body.account_id,
        payload=payload,
    )
    build_and_emit(
        redis_client=app.state.redis,
        private_key=app.state.private_key,
        payment_id=payment_id,
        event_type="VALIDATED",
        service_id=SERVICE_ID,
        actor_id=SERVICE_ID,
        op_type=OP_TYPE,
        channel=CHANNEL,
        amount_jod=body.total_jod,
        beneficiary_id=body.beneficiary_id,
        account_id=body.account_id,
        payload={**payload, "validated_total": f"{amount:.3f}"},
    )
    return {"payment_id": payment_id, "status": "VALIDATED"}


@app.post("/salary-batches/{payment_id}/submit")
def submit_salary_batch(payment_id: str, request: Request) -> dict:
    _require_bank_auth(request)
    settings = app.state.settings
    chain = read_chain(app.state.redis, payment_id)
    if not chain:
        raise HTTPException(status_code=404, detail="Salary batch chain not found")
    if not any(e.type == "LIMIT_CHECKED" for e in chain):
        raise HTTPException(status_code=409, detail="Salary batch has not passed LIMIT_CHECKED")

    head = chain[0]
    client = _get_mtls_client()
    if settings.signer_mode == "guarded":
        resp = client.post(
            f"{settings.guard_url}/authorize",
            json={
                "payment_id": payment_id,
                "op_type": OP_TYPE,
                "channel": CHANNEL,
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
                "channel": CHANNEL,
                "op_type": OP_TYPE,
            },
        )

    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)
    return resp.json()
