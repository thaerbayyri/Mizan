"""Review queue and circuit-breaker reset endpoints. Owner: SEC-3 (P2-F)."""

from __future__ import annotations

import json
import os
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from bank.common.db import db_conn
from guard import audit_log
from guard.review import ReviewError, ReviewItem, apply_review_action

router = APIRouter(tags=["review", "breaker"])
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://flowguard:flowguard@postgres:5432/flowguard")


class ReviewActionBody(BaseModel):
    reviewer_id: str
    reviewer_role: str = "reviewer"
    action: str


class BreakerResetBody(BaseModel):
    operator_id: str
    scope: str = "global"


@router.get("/review")
def list_pending_reviews() -> list[dict[str, Any]]:
    with db_conn(DATABASE_URL, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, payment_id, reason_codes, risk_score, status, payload, created_at
            FROM review_queue
            WHERE status = 'PENDING'
            ORDER BY id DESC
            """
        )
        rows = cur.fetchall()
    return [
        {
            "id": int(r["id"]),
            "payment_id": str(r["payment_id"]),
            "reason_codes": r["reason_codes"],
            "risk_score": float(r["risk_score"]),
            "status": r["status"],
            "payload": r["payload"],
            "created_at": str(r["created_at"]),
        }
        for r in rows
    ]


@router.post("/review/{review_id}")
def act_on_review(review_id: int, body: ReviewActionBody) -> dict[str, Any]:
    with db_conn(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, payment_id, reason_codes, status, payload
                FROM review_queue
                WHERE id = %s
                """,
                (review_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Review item not found")

            payload = row["payload"] if isinstance(row["payload"], dict) else {}
            approvers = list(payload.get("approvers", []))
            actors = set(payload.get("actors", []))
            item = ReviewItem(
                review_id=int(row["id"]),
                payment_id=str(row["payment_id"]),
                reason_codes=list(row["reason_codes"] or []),
                makers_and_checkers=actors,
                approvers=approvers,
                status=str(row["status"]),
            )
            try:
                new_status = apply_review_action(
                    item,
                    reviewer_id=body.reviewer_id,
                    reviewer_role=body.reviewer_role,
                    action=body.action,
                )
            except ReviewError as exc:
                raise HTTPException(status_code=403, detail=str(exc)) from exc

            payload["approvers"] = item.approvers
            cur.execute(
                "UPDATE review_queue SET status = %s, payload = %s::jsonb WHERE id = %s",
                (new_status, json.dumps(payload, ensure_ascii=False), review_id),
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
            },
        )
    return {"id": review_id, "payment_id": item.payment_id, "status": new_status}


@router.get("/breaker")
def get_breaker_state(request: Request) -> dict[str, Any]:
    breaker = getattr(request.app.state, "breaker", None)
    if breaker is None:
        return {"global_frozen": False, "frozen_channels": {}, "hold_channels": {}}
    return breaker.state()


@router.post("/breaker/reset")
def reset_breaker(body: BreakerResetBody, request: Request) -> dict[str, Any]:
    breaker = getattr(request.app.state, "breaker", None)
    if breaker is None:
        raise HTTPException(status_code=503, detail="Circuit breaker unavailable")
    ok = breaker.reset(body.scope, body.operator_id)
    return {"scope": body.scope, "reset_complete": ok, "state": breaker.state()}
