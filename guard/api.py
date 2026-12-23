"""Flow Guard FastAPI service. Owner: SEC-4 (P2-E).

Listens on ``guard_internal:8000`` behind ``guard_nginx`` (mTLS).
Exposes:
- POST /authorize
- GET /health
- GET /decisions?since=&limit=
- Review & breaker router (SEC-3, P2-F) mounted if available
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import ssl
import time
from contextlib import asynccontextmanager
from datetime import UTC
from decimal import Decimal
from typing import Any

import httpx
import redis
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from bank.common.bus import create_redis, read_chain
from bank.common.config import load_settings
from bank.common.contracts import AuthorizeRequest, AuthorizeResponse, Event
from bank.common.db import create_db_pool, db_conn
from bank.common.service_base import build_and_emit
from bank.common.signing import load_private_key, load_registry
from guard import anomaly, audit_log, reasons, sensitive_ops
from guard.anomaly import combined as anomaly_combined
from guard.anomaly.features import live_features, record_event
from guard.attestor import DockerAttestor
from guard.circuit_breaker import CircuitBreaker, DynamicThresholdsProvider, Thresholds
from guard.decision import DecisionContext, DecisionDeps, authorize
from guard.policies import load_policy
from guard.provenance import load_image_lock
from guard.sensitive_ops import HistorySnapshot
from guard.token import mint_allow_token

logger = logging.getLogger("flowguard.api")

POLICY_PATH = os.getenv("POLICY_PATH", "guard/policies.yaml")
REGISTRY_PATH = os.getenv("REGISTRY_PATH", "infra/keys/registry.json")
IMAGE_LOCK_PATH = os.getenv("IMAGE_LOCK_PATH", "guard/trusted_images.lock.json")
GUARD_KEY_PATH = os.getenv("GUARD_KEY_PATH", "/run/secrets/guard.pem")
GUARD_CERT_PATH = os.getenv("GUARD_CERT_PATH", "/run/secrets/guard.crt")
GUARD_TLS_KEY_PATH = os.getenv("GUARD_TLS_KEY_PATH", "/run/secrets/guard.key")
CA_CERT_PATH = os.getenv("CA_CERT_PATH", "/run/secrets/ca.crt")
SIGNER_NGINX_URL = os.getenv("SIGNER_NGINX_URL", "https://signer_nginx:8443")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
GUARD_REDIS_URL = os.getenv("GUARD_REDIS_URL", REDIS_URL)
DATABASE_URL = load_settings("guard").database_url
HISTORY_CACHE_TTL_S = 30.0


def _verify_proxy_secret(request: Request) -> None:
    expected = os.getenv("PROXY_SECRET", "")
    if not expected:
        return
    provided = request.headers.get("X-Proxy-Secret", "")
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=403, detail="INVALID_PROXY_SECRET")


def _verify_admin_auth(request: Request) -> None:
    _verify_proxy_secret(request)
    expected_token = os.getenv("GUARD_ADMIN_TOKEN", "")
    if expected_token:
        provided = request.headers.get("X-Admin-Token", "")
        if not provided or not hmac.compare_digest(provided, expected_token):
            raise HTTPException(status_code=401, detail="UNAUTHORIZED_ADMIN")


def _load_events_from_postgres(payment_id: str, pool: Any = None) -> list[Event]:
    with db_conn(DATABASE_URL, autocommit=True, pool=pool) as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT event_id, payment_id, type, service_id, actor_id, op_type,
                   channel, amount_jod, beneficiary_id, account_id, ts, payload, sig
            FROM events
            WHERE payment_id = %s
            ORDER BY ts ASC, event_id ASC
            """,
            (payment_id,),
        )
        rows = cur.fetchall()
    events: list[Event] = []
    for r in rows:
        ts_val = r["ts"]
        if hasattr(ts_val, "astimezone"):
            utc_ts = ts_val.replace(tzinfo=UTC) if ts_val.tzinfo is None else ts_val.astimezone(UTC)
            ts_str = f"{utc_ts.strftime('%Y-%m-%dT%H:%M:%S')}.{utc_ts.microsecond // 1000:03d}Z"
        else:
            ts_str = str(ts_val)
        payload = (
            r["payload"] if isinstance(r["payload"], dict) else json.loads(r["payload"] or "{}")
        )
        amount_str = f"{Decimal(str(r['amount_jod'])):.3f}"
        events.append(
            Event(
                event_id=str(r["event_id"]),
                payment_id=str(r["payment_id"]),
                type=r["type"],
                service_id=r["service_id"],
                actor_id=r["actor_id"],
                op_type=r["op_type"],
                channel=r["channel"],
                amount_jod=amount_str,
                beneficiary_id=r["beneficiary_id"],
                account_id=r["account_id"],
                ts=ts_str,
                payload=payload,
                sig=r["sig"],
            )
        )
    return events


def _load_events_for_payment(app_obj: FastAPI, payment_id: str) -> list[Event]:
    """Read live payment chain from Redis Streams first (SPEC §5.4), falling back to Postgres."""
    event_redis = getattr(app_obj.state, "event_redis", None)
    if event_redis is not None:
        chain = read_chain(event_redis, payment_id)
        if chain:
            return chain
    pool = getattr(app_obj.state, "db_pool", None)
    return _load_events_from_postgres(payment_id, pool=pool)


def _load_history_snapshot(app_obj: FastAPI, beneficiary_id: str | None) -> HistorySnapshot:
    """Return a short-TTL cached HistorySnapshot of known beneficiaries and seen ops."""
    now = time.monotonic()
    cached = getattr(app_obj.state, "history_cache", None)
    if cached is not None and cached[0] > now:
        seen_ops, known_bens = cached[1], cached[2]
        return HistorySnapshot(
            seen_ops_by_service=seen_ops,
            known_beneficiaries=known_bens,
            beneficiary_id=beneficiary_id,
        )

    pool = getattr(app_obj.state, "db_pool", None)
    seen_ops: dict[str, set[str]] = {}
    known_bens: set[str] = set()
    try:
        with db_conn(DATABASE_URL, autocommit=True, pool=pool) as conn, conn.cursor() as cur:
            cur.execute("SELECT id FROM beneficiaries")
            known_bens = {str(r["id"]) for r in cur.fetchall()}
            cur.execute("SELECT DISTINCT service_id, op_type FROM events WHERE op_type IS NOT NULL")
            for r in cur.fetchall():
                seen_ops.setdefault(str(r["service_id"]), set()).add(str(r["op_type"]))
        app_obj.state.history_cache = (now + HISTORY_CACHE_TTL_S, seen_ops, known_bens)
    except Exception:  # noqa: BLE001
        logger.warning("failed to refresh history snapshot; using empty fallback")
    return HistorySnapshot(
        seen_ops_by_service=seen_ops,
        known_beneficiaries=known_bens,
        beneficiary_id=beneficiary_id,
    )


def _forward_to_signer(
    app_obj: FastAPI, req: AuthorizeRequest, ctx: DecisionContext
) -> dict[str, Any]:
    guard_key = app_obj.state.guard_key
    account_id = (
        ctx.account_id or req.account_id or (ctx.events[0].account_id if ctx.events else "")
    )
    beneficiary_id = (
        ctx.beneficiary_id
        or req.beneficiary_id
        or (ctx.events[0].beneficiary_id if ctx.events else "")
    )
    if not account_id or not beneficiary_id:
        raise RuntimeError("Missing account_id or beneficiary_id for signing")

    build_and_emit(
        redis_client=app_obj.state.event_redis,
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
    token = mint_allow_token(
        req,
        guard_key,
        account_id=account_id,
        beneficiary_id=beneficiary_id,
    )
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
    app_obj: FastAPI,
    *,
    decision: str,
    payment_id: str | None,
    reason_codes: list[str],
    request: dict[str, Any],
) -> dict[str, Any]:
    pool = getattr(app_obj.state, "db_pool", None)
    with db_conn(DATABASE_URL, pool=pool) as conn:
        return audit_log.append(
            conn,
            decision=decision,
            payment_id=payment_id,
            reason_codes=reason_codes,
            request=request,
        )


def _enqueue_review(
    app_obj: FastAPI,
    req: AuthorizeRequest,
    ctx: DecisionContext,
    reason_codes: list[str],
    risk_score: float,
) -> None:
    del ctx, risk_score
    pool = getattr(app_obj.state, "db_pool", None)
    with db_conn(DATABASE_URL, pool=pool) as conn, conn.cursor() as cur:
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
    env_mode = os.getenv("ENV", "production").lower()
    is_test = env_mode == "test"

    # Refuse to start on invalid policy.
    policy = load_policy(POLICY_PATH)
    app_obj.state.policy = policy

    if not os.path.isfile(REGISTRY_PATH):
        if not is_test:
            raise RuntimeError(f"Key registry missing at {REGISTRY_PATH}")
        app_obj.state.registry = {}
    else:
        app_obj.state.registry = load_registry(REGISTRY_PATH)

    app_obj.state.image_lock = load_image_lock(IMAGE_LOCK_PATH)

    if not os.path.isfile(GUARD_KEY_PATH):
        if not is_test:
            raise RuntimeError(f"Guard Ed25519 private key missing at {GUARD_KEY_PATH}")
        app_obj.state.guard_key = None
    else:
        app_obj.state.guard_key = load_private_key(GUARD_KEY_PATH)

    app_obj.state.event_redis = create_redis(REDIS_URL, socket_timeout=2.0)
    app_obj.state.guard_redis = create_redis(GUARD_REDIS_URL, socket_timeout=2.0)
    app_obj.state.redis = app_obj.state.guard_redis
    app_obj.state.db_pool = create_db_pool(DATABASE_URL) if DATABASE_URL else None
    app_obj.state.attestor = DockerAttestor()
    app_obj.state.history_cache = None

    # Ensure anomaly backend is loaded and MODEL_DEGRADED is accurate.
    anomaly.reload_backend()

    cb_pol = policy.circuit_breaker
    thresholds = Thresholds(
        per_account_max_jod_60s=Decimal(str(cb_pol.per_account_max_jod_60s)),
        per_channel_max_jod_60s=Decimal(str(cb_pol.per_channel_max_jod_60s)),
        global_max_jod_60s=Decimal(str(cb_pol.global_max_jod_60s)),
        channels_simultaneous_alert=cb_pol.channels_simultaneous_alert,
    )
    app_obj.state.breaker = CircuitBreaker(
        app_obj.state.guard_redis,
        thresholds_provider=DynamicThresholdsProvider(
            fallback=thresholds, k_std=cb_pol.dynamic_k_std
        ),
    )

    if not (
        os.path.isfile(CA_CERT_PATH)
        and os.path.isfile(GUARD_CERT_PATH)
        and os.path.isfile(GUARD_TLS_KEY_PATH)
    ):
        if not is_test:
            raise RuntimeError(
                f"mTLS certs missing (CA={CA_CERT_PATH}, cert={GUARD_CERT_PATH}, key={GUARD_TLS_KEY_PATH})"
            )
        app_obj.state.signer_client = httpx.Client(timeout=5.0)
    else:
        tls_ctx = ssl.create_default_context(cafile=CA_CERT_PATH)
        tls_ctx.load_cert_chain(certfile=GUARD_CERT_PATH, keyfile=GUARD_TLS_KEY_PATH)
        app_obj.state.signer_client = httpx.Client(verify=tls_ctx, timeout=5.0)

    try:
        yield
    finally:
        app_obj.state.signer_client.close()
        app_obj.state.attestor.close()
        app_obj.state.event_redis.close()
        if app_obj.state.guard_redis is not app_obj.state.event_redis:
            app_obj.state.guard_redis.close()
        if app_obj.state.db_pool is not None:
            app_obj.state.db_pool.close()


app = FastAPI(title="Flow Guard — Policy & Decision Service", lifespan=lifespan)

# Mount SEC-3 review & breaker management router when available.
try:
    from guard.api_review import router as review_router

    app.include_router(review_router)
except ImportError:
    review_router = None  # type: ignore[assignment]


@app.get("/health")
def health() -> JSONResponse:
    redis_ok = False
    pg_ok = False
    try:
        redis_ok = bool(app.state.guard_redis.ping()) and bool(app.state.event_redis.ping())
    except (redis.RedisError, OSError, AttributeError):
        redis_ok = False
    try:
        pool = getattr(app.state, "db_pool", None)
        with db_conn(DATABASE_URL, autocommit=True, pool=pool) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            pg_ok = True
    except Exception:  # noqa: BLE001
        pg_ok = False
    healthy = redis_ok and pg_ok
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ok" if healthy else "degraded",
            "redis": redis_ok,
            "postgres": pg_ok,
            "policy_loaded": getattr(app.state, "policy", None) is not None,
            "model_degraded": bool(getattr(anomaly, "MODEL_DEGRADED", False)),
        },
    )


@app.post("/authorize", response_model=AuthorizeResponse)
def authorize_endpoint(req: AuthorizeRequest, request: Request) -> AuthorizeResponse:
    _verify_proxy_secret(request)
    cn = request.headers.get("X-Client-CN")
    ip = request.headers.get("X-Real-IP")
    if not cn or not ip:
        raise HTTPException(status_code=403, detail="Missing mTLS identity headers")

    try:
        events = _load_events_for_payment(app, req.payment_id)
    except Exception:
        logger.exception("failed to load event chain for payment_id=%s", req.payment_id)
        ar, en = reasons.to(["GUARD_ERROR"])
        return AuthorizeResponse(
            decision="BLOCK",
            reason_codes=["GUARD_ERROR"],
            reasons_ar=ar,
            reasons_en=en,
            risk_score=1.0,
            latency_ms=0.0,
        )

    account_id = req.account_id or (events[0].account_id if events else None)
    beneficiary_id = req.beneficiary_id or (events[0].beneficiary_id if events else None)
    history = _load_history_snapshot(app, beneficiary_id)

    ctx = DecisionContext(
        cn=cn,
        ip=ip,
        events=events,
        account_id=account_id,
        beneficiary_id=beneficiary_id,
        history=history,
    )

    def _live_anomaly_score(r: AuthorizeRequest, evs: list[Event]):
        created_ev = next((e for e in evs if e.type == "CREATED"), None)
        vec = None
        if created_ev is not None and getattr(app.state, "guard_redis", None) is not None:
            try:
                record_event(created_ev, app.state.guard_redis)
                vec = live_features(
                    r.service_id,
                    time.time(),
                    app.state.guard_redis,
                    ctx=anomaly_combined.get_feature_context(),
                )
            except Exception:  # noqa: BLE001
                vec = None
        if vec is not None and getattr(anomaly, "_ACTIVE_BACKEND", "") == "combined":
            return anomaly_combined.score(r, evs, feature_vector=vec)
        return anomaly.score(r, evs)

    deps = DecisionDeps(
        policy=app.state.policy,
        registry=app.state.registry,
        image_lock=app.state.image_lock,
        attestor=app.state.attestor,
        redis_client=app.state.guard_redis,
        breaker=app.state.breaker,
        audit_append=lambda **kw: _audit_append_db(app, **kw),
        sensitive_check=sensitive_ops.check_for_decision,
        anomaly_score=_live_anomaly_score,
        review_enqueue=lambda r, c, codes, sc: _enqueue_review(app, r, c, codes, sc),
        forward_to_signer=(
            (lambda r, c: _forward_to_signer(app, r, c))
            if app.state.guard_key is not None
            else None
        ),
    )
    return authorize(req, ctx, deps)


@app.get("/decisions")
def get_decisions(
    request: Request,
    since: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
    include_admin: bool = Query(default=False),
) -> list[dict[str, Any]]:
    _verify_admin_auth(request)
    pool = getattr(app.state, "db_pool", None)
    decision_filter = (
        "" if include_admin else "AND decision IN ('ALLOW', 'HOLD', 'BLOCK', 'FREEZE')"
    )
    order_clause = "ORDER BY id ASC" if since > 0 else "ORDER BY id DESC"
    with db_conn(DATABASE_URL, autocommit=True, pool=pool) as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT id, ts, payment_id, decision, reason_codes, request
            FROM audit_log
            WHERE id > %s {decision_filter}
            {order_clause}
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
