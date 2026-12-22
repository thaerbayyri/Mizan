"""Flow Guard FastAPI service. Owner: SEC-4 (P2-E).

Listens on ``guard_internal:8000`` behind ``guard_nginx`` (mTLS).
Exposes:
- POST /authorize
- GET /health
- GET /decisions?since=&limit=
- Review & breaker router (SEC-3, P2-F) mounted if available
"""

from __future__ import annotations

import json
import os
import ssl
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Any

import httpx
import redis
from fastapi import FastAPI, HTTPException, Query, Request

from bank.common.config import load_settings
from bank.common.contracts import AuthorizeRequest, AuthorizeResponse, Event
from bank.common.db import db_conn
from bank.common.service_base import build_and_emit
from bank.common.signing import load_private_key, load_registry
from guard import anomaly, audit_log, reasons, sensitive_ops
from guard.attestor import DockerAttestor
from guard.circuit_breaker import CircuitBreaker, DynamicThresholdsProvider, Thresholds
from guard.decision import DecisionContext, DecisionDeps, authorize
from guard.policies import load_policy
from guard.provenance import load_image_lock
from guard.token import mint_allow_token

POLICY_PATH = os.getenv("POLICY_PATH", "guard/policies.yaml")
REGISTRY_PATH = os.getenv("REGISTRY_PATH", "infra/keys/registry.json")
IMAGE_LOCK_PATH = os.getenv("IMAGE_LOCK_PATH", "guard/trusted_images.lock.json")
GUARD_KEY_PATH = os.getenv("GUARD_KEY_PATH", "/run/secrets/guard.pem")
GUARD_CERT_PATH = os.getenv("GUARD_CERT_PATH", "/run/secrets/guard.crt")
GUARD_TLS_KEY_PATH = os.getenv("GUARD_TLS_KEY_PATH", "/run/secrets/guard.key")
CA_CERT_PATH = os.getenv("CA_CERT_PATH", "/run/secrets/ca.crt")
SIGNER_NGINX_URL = os.getenv("SIGNER_NGINX_URL", "https://signer_nginx:8443")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
DATABASE_URL = load_settings("guard").database_url


def _load_events_for_payment(payment_id: str) -> list[Event]:
    with db_conn(DATABASE_URL, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT event_id, payment_id, type, service_id, actor_id, op_type,
                   channel, amount_jod, beneficiary_id, account_id, ts, payload, sig
            FROM events
            WHERE payment_id = %s
            ORDER BY ts ASC
            """,
            (payment_id,),
        )
        rows = cur.fetchall()
    events: list[Event] = []
    for r in rows:
        ts_val = r["ts"]
        if hasattr(ts_val, "strftime"):
            ts_str = f"{ts_val.strftime('%Y-%m-%dT%H:%M:%S')}.{ts_val.microsecond // 1000:03d}Z"
        else:
            ts_str = str(ts_val)
        payload = (
            r["payload"] if isinstance(r["payload"], dict) else json.loads(r["payload"] or "{}")
        )
        events.append(
            Event(
                event_id=str(r["event_id"]),
                payment_id=str(r["payment_id"]),
                type=r["type"],
                service_id=r["service_id"],
                actor_id=r["actor_id"],
                op_type=r["op_type"],
                channel=r["channel"],
                amount_jod=f"{float(r['amount_jod']):.3f}",
                beneficiary_id=r["beneficiary_id"],
                account_id=r["account_id"],
                ts=ts_str,
                payload=payload,
                sig=r["sig"],
            )
        )
    return events


def _forward_to_signer(
    app_obj: FastAPI, req: AuthorizeRequest, ctx: DecisionContext
) -> dict[str, Any]:
    guard_key = app_obj.state.guard_key
    account_id = ctx.account_id or (ctx.events[0].account_id if ctx.events else "acc-unknown")
    beneficiary_id = ctx.beneficiary_id or (
        ctx.events[0].beneficiary_id if ctx.events else "ben-unknown"
    )
    build_and_emit(
        redis_client=app_obj.state.redis,
        private_key=guard_key,
        payment_id=req.payment_id,
        event_type="SIGN_REQUESTED",
        service_id="guard",
        actor_id="guard",
        op_type=req.op_type,
        channel=req.channel,
        amount_jod=req.amount_jod,
        beneficiary_id=beneficiary_id,
        account_id=account_id,
    )
    token = mint_allow_token(req, guard_key)
    sign_body = {
        "payment_id": req.payment_id,
        "account_id": account_id,
        "beneficiary_id": beneficiary_id,
        "amount_jod": req.amount_jod,
        "channel": req.channel,
        "op_type": req.op_type,
    }
    headers = {"X-Guard-Token": token}
    client: httpx.Client = app_obj.state.signer_client
    resp = client.post(f"{SIGNER_NGINX_URL}/sign", json=sign_body, headers=headers)
    resp.raise_for_status()
    return resp.json()


def _audit_append_db(
    *,
    decision: str,
    payment_id: str | None,
    reason_codes: list[str],
    request: dict[str, Any],
) -> dict[str, Any]:
    with db_conn(DATABASE_URL) as conn:
        return audit_log.append(
            conn,
            decision=decision,
            payment_id=payment_id,
            reason_codes=reason_codes,
            request=request,
        )


def _enqueue_review(
    req: AuthorizeRequest,
    ctx: DecisionContext,
    reason_codes: list[str],
    risk_score: float,
) -> None:
    del ctx, risk_score
    with db_conn(DATABASE_URL) as conn, conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO review_queue (payment_id, reason_codes, status, reviewers)
            VALUES (%s, %s::jsonb, 'pending', '[]'::jsonb)
            """,
            (
                req.payment_id,
                json.dumps(reason_codes, ensure_ascii=False),
            ),
        )
        conn.commit()


@asynccontextmanager
async def lifespan(app_obj: FastAPI):
    # Refuse to start on invalid policy.
    policy = load_policy(POLICY_PATH)
    app_obj.state.policy = policy
    app_obj.state.registry = load_registry(REGISTRY_PATH) if os.path.isfile(REGISTRY_PATH) else {}
    app_obj.state.image_lock = load_image_lock(IMAGE_LOCK_PATH)
    app_obj.state.guard_key = (
        load_private_key(GUARD_KEY_PATH) if os.path.isfile(GUARD_KEY_PATH) else None
    )
    app_obj.state.redis = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    app_obj.state.attestor = DockerAttestor()
    cb_pol = policy.circuit_breaker
    thresholds = Thresholds(
        per_account_max_jod_60s=Decimal(str(cb_pol.per_account_max_jod_60s)),
        per_channel_max_jod_60s=Decimal(str(cb_pol.per_channel_max_jod_60s)),
        global_max_jod_60s=Decimal(str(cb_pol.global_max_jod_60s)),
        channels_simultaneous_alert=cb_pol.channels_simultaneous_alert,
    )
    app_obj.state.breaker = CircuitBreaker(
        app_obj.state.redis,
        thresholds_provider=DynamicThresholdsProvider(
            fallback=thresholds, k_std=cb_pol.dynamic_k_std
        ),
    )
    verify: ssl.SSLContext | bool = False
    if os.path.isfile(CA_CERT_PATH):
        ctx = ssl.create_default_context(cafile=CA_CERT_PATH)
        if os.path.isfile(GUARD_CERT_PATH) and os.path.isfile(GUARD_TLS_KEY_PATH):
            ctx.load_cert_chain(certfile=GUARD_CERT_PATH, keyfile=GUARD_TLS_KEY_PATH)
        verify = ctx
    app.state.signer_client = httpx.Client(verify=verify, timeout=5.0)
    try:
        yield
    finally:
        app.state.signer_client.close()


app = FastAPI(title="Flow Guard — Policy & Decision Service", lifespan=lifespan)

# Mount SEC-3 review & breaker management router when available.
try:
    from guard.api_review import router as review_router

    app.include_router(review_router)
except ImportError:
    review_router = None  # type: ignore[assignment]


@app.get("/health")
def health() -> dict[str, Any]:
    redis_ok = False
    pg_ok = False
    try:
        redis_ok = bool(app.state.redis.ping())
    except (redis.RedisError, OSError):
        redis_ok = False
    try:
        with db_conn(DATABASE_URL, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            pg_ok = True
    except (OSError, RuntimeError, Exception):  # noqa: BLE001
        pg_ok = False
    return {
        "status": "ok" if (redis_ok and pg_ok) else "degraded",
        "redis": redis_ok,
        "postgres": pg_ok,
        "policy_loaded": getattr(app.state, "policy", None) is not None,
        "model_degraded": bool(getattr(anomaly, "MODEL_DEGRADED", False)),
    }


@app.post("/authorize", response_model=AuthorizeResponse)
def authorize_endpoint(req: AuthorizeRequest, request: Request) -> AuthorizeResponse:
    cn = request.headers.get("X-Client-CN")
    ip = request.headers.get("X-Real-IP")
    if not cn or not ip:
        raise HTTPException(status_code=403, detail="Missing mTLS identity headers")

    try:
        events = _load_events_for_payment(req.payment_id)
    except Exception:  # noqa: BLE001
        events = []

    account_id = events[0].account_id if events else None
    beneficiary_id = events[0].beneficiary_id if events else None

    ctx = DecisionContext(
        cn=cn,
        ip=ip,
        events=events,
        account_id=account_id,
        beneficiary_id=beneficiary_id,
    )
    deps = DecisionDeps(
        policy=app.state.policy,
        registry=app.state.registry,
        image_lock=app.state.image_lock,
        attestor=app.state.attestor,
        redis_client=app.state.redis,
        breaker=app.state.breaker,
        audit_append=_audit_append_db,
        sensitive_check=sensitive_ops.check_for_decision,
        anomaly_score=anomaly.score,
        review_enqueue=_enqueue_review,
        forward_to_signer=(
            (lambda r, c: _forward_to_signer(app, r, c))
            if app.state.guard_key is not None
            else None
        ),
    )
    return authorize(req, ctx, deps)


@app.get("/decisions")
def get_decisions(
    since: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
) -> list[dict[str, Any]]:
    with db_conn(DATABASE_URL, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, ts, payment_id, decision, reason_codes, request
            FROM audit_log
            WHERE id > %s
            ORDER BY id DESC
            LIMIT %s
            """,
            (since, limit),
        )
        rows = cur.fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        codes = list(r["reason_codes"] or [])
        ar, en = reasons.to(codes)
        out.append(
            {
                "id": int(r["id"]),
                "ts": r["ts"].isoformat() if hasattr(r["ts"], "isoformat") else str(r["ts"]),
                "payment_id": str(r["payment_id"]) if r["payment_id"] else None,
                "decision": r["decision"],
                "reason_codes": codes,
                "reasons_ar": ar,
                "reasons_en": en,
                "request": r["request"],
            }
        )
    return out
