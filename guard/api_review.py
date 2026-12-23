"""Review queue and circuit-breaker reset endpoints. Owner: SEC-3 (P2-F)."""

from __future__ import annotations

import hmac
import json
import os
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from bank.common.config import load_settings
from bank.common.contracts import AuthorizeRequest
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit
from guard import audit_log
from guard.review import ReviewError, ReviewItem, apply_review_action
from guard.token import mint_allow_token

router = APIRouter(tags=["review", "breaker"])
DATABASE_URL = load_settings("guard").database_url
SIGNER_NGINX_URL = os.getenv("SIGNER_NGINX_URL", "https://signer_nginx:8443")


def _verify_admin(request: Request) -> None:
    expected_proxy = os.getenv("PROXY_SECRET", "")
    if expected_proxy:
        provided_proxy = request.headers.get("X-Proxy-Secret", "")
        if not provided_proxy or not hmac.compare_digest(provided_proxy, expected_proxy):
            raise HTTPException(status_code=403, detail="INVALID_PROXY_SECRET")
    expected_token = os.getenv("GUARD_ADMIN_TOKEN", "")
    if expected_token:
        provided_token = request.headers.get("X-Admin-Token", "")
        if not provided_token or not hmac.compare_digest(provided_token, expected_token):
            raise HTTPException(status_code=401, detail="UNAUTHORIZED_ADMIN")


class ReviewActionBody(BaseModel):
    reviewer_id: str
    action: str


class BreakerResetBody(BaseModel):
    operator_id: str
    scope: str = "global"


@router.get("/review")
def list_pending_reviews(
    request: Request,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict[str, Any]]:
    _verify_admin(request)
    pool = getattr(request.app.state, "db_pool", None)
    with db_conn(DATABASE_URL, autocommit=True, pool=pool) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, payment_id, reason_codes, status, created_at, reviewers
            FROM review_queue
            WHERE status = 'pending'
            ORDER BY id DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cur.fetchall()
    return [
        {
            "id": int(r["id"]),
            "payment_id": str(r["payment_id"]),
            "reason_codes": r["reason_codes"],
            "status": r["status"],
            "created_at": str(r["created_at"]),
            "reviewers": r["reviewers"],
        }
        for r in rows
    ]


def _forward_approved_hold(request: Request, payment_id: str, conn: Any) -> dict[str, Any] | None:
    """Emit SIGN_REQUESTED, mint X-Guard-Token, and forward approved hold to signer."""
    guard_key = getattr(request.app.state, "guard_key", None)
    signer_client = getattr(request.app.state, "signer_client", None)
    event_redis = getattr(request.app.state, "event_redis", None)
    if guard_key is None or signer_client is None or event_redis is None:
        return None

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT service_id, op_type, channel, amount_jod, beneficiary_id, account_id
            FROM events
            WHERE payment_id = %s AND type = 'CREATED'
            ORDER BY ts ASC LIMIT 1
            """,
            (payment_id,),
        )
        ev = cur.fetchone()
    if ev is None:
        return None

    amount_str = (
        f"{ev['amount_jod']:.3f}" if not isinstance(ev["amount_jod"], str) else ev["amount_jod"]
    )
    req = AuthorizeRequest(
        payment_id=payment_id,
        op_type=ev["op_type"],
        channel=ev["channel"],
        amount_jod=amount_str,
        service_id=ev["service_id"],
        account_id=ev["account_id"],
        beneficiary_id=ev["beneficiary_id"],
    )
    build_and_emit(
        redis_client=event_redis,
        private_key=guard_key,
        payment_id=payment_id,
        event_type="SIGN_REQUESTED",
        service_id="guard",
        actor_id="guard",
        op_type=req.op_type,
        channel=req.channel,
        amount_jod=req.amount_jod,
        beneficiary_id=str(ev["beneficiary_id"]),
        account_id=str(ev["account_id"]),
    )
    token = mint_allow_token(
        req,
        guard_key,
        account_id=str(ev["account_id"]),
        beneficiary_id=str(ev["beneficiary_id"]),
    )
    resp = signer_client.post(
        f"{SIGNER_NGINX_URL}/sign",
        json={
            "payment_id": payment_id,
            "account_id": str(ev["account_id"]),
            "beneficiary_id": str(ev["beneficiary_id"]),
            "amount_jod": req.amount_jod,
            "channel": req.channel,
            "op_type": req.op_type,
        },
        headers={"X-Guard-Token": token},
    )
    resp.raise_for_status()
    return resp.json()


@router.post("/review/{review_id}")
def act_on_review(review_id: int, body: ReviewActionBody, request: Request) -> dict[str, Any]:
    _verify_admin(request)
    pool = getattr(request.app.state, "db_pool", None)
    with db_conn(DATABASE_URL, pool=pool) as conn:
        with conn.cursor() as cur:
            # Verify reviewer role from employees table (never trust caller-supplied role).
            cur.execute("SELECT role FROM employees WHERE id = %s", (body.reviewer_id,))
            emp = cur.fetchone()
            if emp is None:
                raise HTTPException(status_code=403, detail="Unknown reviewer_id")
            reviewer_role = str(emp["role"])

            # Row lock prevents concurrent lost updates.
            cur.execute(
                """
                SELECT id, payment_id, reason_codes, status, reviewers
                FROM review_queue
                WHERE id = %s
                FOR UPDATE
                """,
                (review_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Review item not found")

            payment_id = str(row["payment_id"])
            # Load makers & checkers from events to enforce Separation of Duties.
            cur.execute(
                """
                SELECT DISTINCT actor_id
                FROM events
                WHERE payment_id = %s AND type IN ('CREATED', 'APPROVED')
                """,
                (payment_id,),
            )
            makers_and_checkers = {str(r["actor_id"]) for r in cur.fetchall() if r["actor_id"]}

            approvers = list(row["reviewers"] or [])
            item = ReviewItem(
                review_id=int(row["id"]),
                payment_id=payment_id,
                reason_codes=list(row["reason_codes"] or []),
                makers_and_checkers=makers_and_checkers,
                approvers=approvers,
                status=str(row["status"]).upper(),
            )
            try:
                new_status = apply_review_action(
                    item,
                    reviewer_id=body.reviewer_id,
                    reviewer_role=reviewer_role,
                    action=body.action,
                )
            except ReviewError as exc:
                raise HTTPException(status_code=403, detail=str(exc)) from exc

            db_status = new_status.lower()
            cur.execute(
                "UPDATE review_queue SET status = %s, reviewers = %s::jsonb WHERE id = %s",
                (db_status, json.dumps(item.approvers, ensure_ascii=False), review_id),
            )
        audit_log.append(
            conn,
            decision="REVIEW",
            payment_id=item.payment_id,
            reason_codes=item.reason_codes,
            request={
                "review_id": review_id,
                "reviewer_id": body.reviewer_id,
                "action": body.action,
                "status": db_status,
                "approvals": len(item.approvers),
                "required_approvals": item.required_approvals,
            },
            commit=False,
        )
        conn.commit()

        sign_result = None
        if db_status == "approved":
            sign_result = _forward_approved_hold(request, item.payment_id, conn)

    return {
        "id": review_id,
        "payment_id": item.payment_id,
        "status": db_status,
        "approvals": len(item.approvers),
        "required_approvals": item.required_approvals,
        "signed": sign_result is not None,
    }


@router.get("/breaker")
def get_breaker_state(request: Request) -> dict[str, Any]:
    _verify_admin(request)
    breaker = getattr(request.app.state, "breaker", None)
    if breaker is None:
        return {"global_frozen": False, "frozen_channels": {}, "hold_channels": {}}
    return breaker.state()


@router.post("/breaker/reset")
def reset_breaker(body: BreakerResetBody, request: Request) -> dict[str, Any]:
    _verify_admin(request)
    breaker = getattr(request.app.state, "breaker", None)
    if breaker is None:
        raise HTTPException(status_code=503, detail="Circuit breaker unavailable")

    pool = getattr(request.app.state, "db_pool", None)
    with db_conn(DATABASE_URL, pool=pool) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT role FROM employees WHERE id = %s", (body.operator_id,))
            emp = cur.fetchone()
            if emp is None or str(emp["role"]) != "operator":
                raise HTTPException(
                    status_code=403,
                    detail="Only registered users with role 'operator' may reset the breaker",
                )
        try:
            status = breaker.reset(body.operator_id, scope=body.scope)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

        audit_log.append(
            conn,
            decision="BREAKER_RESET",
            payment_id=None,
            reason_codes=[],
            request={
                "operator_id": body.operator_id,
                "scope": body.scope,
                "status": status,
            },
        )
    return {"scope": body.scope, "status": status, "state": breaker.state()}
