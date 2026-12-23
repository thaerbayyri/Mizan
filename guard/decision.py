"""Guard decision orchestrator following docs/SPEC.md §5.8. Owner: SEC-4 (P2-E).

Order:
1. provenance (mTLS CN + pinned image ID + allowed op)
2. state machine (signatures, emitters, order, maker!=checker, dual approval, timeouts)
3. idempotency (Redis SET NX EX 86400)
4. circuit breaker (sliding-window velocity & multi-channel)
5. sensitive ops (human review -> HOLD)
6. anomaly score (Markov + IForest -> HOLD only, never BLOCK alone)

Every decision is appended to the hash-chained audit log BEFORE returning.
Any unexpected exception fails closed (BLOCK with GUARD_ERROR).
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from bank.common.contracts import AuthorizeRequest, AuthorizeResponse, Decision, Event
from guard import idempotency, provenance, reasons, state_machine
from guard.circuit_breaker import BreakerLevel, CircuitBreaker
from guard.policies import Policy

logger = logging.getLogger("flowguard.decision")


@dataclass
class DecisionContext:
    cn: str | None
    ip: str | None
    events: list[Event] = field(default_factory=list)
    account_id: str | None = None
    beneficiary_id: str | None = None
    now: datetime | None = None
    skip_image_check: bool | None = None
    history: Any = None


@dataclass
class DecisionDeps:
    policy: Policy
    registry: dict[str, Any]
    image_lock: dict[str, list[str]]
    attestor: Any
    redis_client: Any
    breaker: CircuitBreaker | None
    audit_append: Callable[..., dict[str, Any]]
    sensitive_check: (
        Callable[[AuthorizeRequest, DecisionContext, Policy, datetime], list[str]] | None
    ) = None
    anomaly_score: Callable[[AuthorizeRequest, list[Event]], Any] | None = None
    review_enqueue: Callable[[AuthorizeRequest, DecisionContext, list[str], float], None] | None = (
        None
    )
    forward_to_signer: Callable[[AuthorizeRequest, DecisionContext], dict[str, Any]] | None = None


def _build_response(
    decision: Decision,
    reason_codes: list[str],
    risk_score: float,
    latency_ms: float,
) -> AuthorizeResponse:
    ar, en = reasons.to(reason_codes)
    return AuthorizeResponse(
        decision=decision,
        reason_codes=reason_codes,
        reasons_ar=ar,
        reasons_en=en,
        risk_score=round(min(1.0, max(0.0, risk_score)), 4),
        latency_ms=round(latency_ms, 3),
    )


def _safe_audit(
    deps: DecisionDeps,
    decision: Decision,
    req: AuthorizeRequest,
    reason_codes: list[str],
    ctx: DecisionContext,
    risk_score: float,
) -> None:
    payload = req.model_dump(mode="json")
    payload["cn"] = ctx.cn
    payload["ip"] = ctx.ip
    payload["risk_score"] = round(risk_score, 4)
    deps.audit_append(
        decision=decision,
        payment_id=req.payment_id,
        reason_codes=reason_codes,
        request=payload,
    )


def authorize(
    req: AuthorizeRequest,
    ctx: DecisionContext,
    deps: DecisionDeps,
) -> AuthorizeResponse:
    """Evaluate *req* and return an :class:`AuthorizeResponse` (audit logged first)."""
    t0 = time.perf_counter()
    now = ctx.now if ctx.now is not None else datetime.now(UTC)
    decision: Decision = "BLOCK"
    reason_codes: list[str] = []
    risk_score = 0.0

    claimed_idempotency = False
    audited_allow = False

    try:
        # 1. Provenance (mTLS CN + pinned image ID + allowed op + channel)
        prov = provenance.trusted(
            ctx.cn,
            ctx.ip,
            req.op_type,
            deps.policy,
            deps.image_lock,
            deps.attestor,
            channel=req.channel,
            skip_image_check=ctx.skip_image_check,
        )
        if not prov.ok:
            decision = "BLOCK"
            reason_codes = list(prov.reasons)
            risk_score = 1.0
        else:
            # 2. State machine (approval chain + signatures + timeouts)
            sm = state_machine.evaluate(ctx.events, req, deps.policy, deps.registry, now=now)
            if not sm.ok:
                decision = "BLOCK"
                reason_codes = list(sm.reasons)
                risk_score = 1.0
            # 3. Idempotency pre-check (do not burn payment_id until ALLOW is reached)
            elif deps.redis_client is not None and idempotency.is_claimed(
                req.payment_id, deps.redis_client
            ):
                decision = "BLOCK"
                reason_codes = ["DUPLICATE_SIGN_REQUEST"]
                risk_score = 0.9
            else:
                # 4. Circuit breaker
                trip_level = BreakerLevel.NORMAL
                if deps.breaker is not None:
                    trip = deps.breaker.check_and_record(req, account_id=ctx.account_id)
                    trip_level = trip.level
                    if trip.level in (BreakerLevel.CHANNEL_FROZEN, BreakerLevel.GLOBAL_FROZEN):
                        decision = "FREEZE"
                        reason_codes = list(trip.reason_codes) or ["VELOCITY_EXCEEDED"]
                        risk_score = 1.0
                    elif trip.level == BreakerLevel.HOLD_NEW:
                        decision = "HOLD"
                        reason_codes = list(trip.reason_codes) or ["VELOCITY_EXCEEDED"]
                        risk_score = 0.85

                if trip_level in (BreakerLevel.NORMAL, BreakerLevel.HOLD_NEW):
                    hold_reasons = list(reason_codes) if trip_level == BreakerLevel.HOLD_NEW else []

                    # 5. Sensitive ops (always HOLD for human review)
                    if deps.sensitive_check is not None:
                        sens_codes = deps.sensitive_check(req, ctx, deps.policy, now)
                        for code in sens_codes:
                            if code not in hold_reasons:
                                hold_reasons.append(code)
                        if sens_codes:
                            risk_score = max(risk_score, 0.75)

                    # 6. Anomaly scoring (can only HOLD, never BLOCK alone)
                    if deps.policy.anomaly.enabled and deps.anomaly_score is not None:
                        try:
                            anom = deps.anomaly_score(req, ctx.events)
                            risk_score = max(risk_score, float(anom.score))
                            if anom.is_anomalous and "UNUSUAL_SEQUENCE" not in hold_reasons:
                                hold_reasons.append("UNUSUAL_SEQUENCE")
                        except Exception:
                            logger.exception(
                                "anomaly scorer error for payment_id=%s", req.payment_id
                            )
                            if "UNUSUAL_SEQUENCE" not in hold_reasons:
                                hold_reasons.append("UNUSUAL_SEQUENCE")
                            risk_score = max(risk_score, 0.7)

                    if hold_reasons:
                        decision = "HOLD"
                        reason_codes = hold_reasons
                    elif deps.redis_client is not None and not idempotency.claim(
                        req.payment_id, deps.redis_client
                    ):
                        decision = "BLOCK"
                        reason_codes = ["DUPLICATE_SIGN_REQUEST"]
                        risk_score = 0.9
                    else:
                        claimed_idempotency = deps.redis_client is not None
                        decision = "ALLOW"
                        reason_codes = []

        # Persist to append-only hash-chained audit log BEFORE returning / forwarding.
        _safe_audit(deps, decision, req, reason_codes, ctx, risk_score)
        if decision == "ALLOW":
            audited_allow = True

        if decision == "HOLD" and deps.review_enqueue is not None:
            deps.review_enqueue(req, ctx, reason_codes, risk_score)

        if decision == "ALLOW" and deps.forward_to_signer is not None:
            deps.forward_to_signer(req, ctx)

    except Exception:
        logger.exception("guard internal error payment_id=%s", req.payment_id)
        if claimed_idempotency and not audited_allow and deps.redis_client is not None:
            try:
                idempotency.release(req.payment_id, deps.redis_client)
            except Exception:  # noqa: BLE001
                logger.warning("failed to release idempotency key for %s", req.payment_id)
        decision = "BLOCK"
        reason_codes = ["GUARD_ERROR"]
        risk_score = 1.0
        # If ALLOW was already audited before signer dispatch failed, do NOT write
        # a contradictory BLOCK row (reconcile against signer/ledger instead).
        if not audited_allow:
            try:
                _safe_audit(deps, decision, req, reason_codes, ctx, risk_score)
            except Exception:  # noqa: BLE001
                logger.critical(
                    "failed to write GUARD_ERROR audit row for payment_id=%s", req.payment_id
                )

    latency_ms = (time.perf_counter() - t0) * 1000.0
    logger.info(
        json.dumps(
            {
                "payment_id": req.payment_id,
                "cn": ctx.cn,
                "decision": decision,
                "reason_codes": reason_codes,
                "risk_score": round(risk_score, 4),
                "latency_ms": round(latency_ms, 3),
            },
            ensure_ascii=False,
        )
    )
    return _build_response(decision, reason_codes, risk_score, latency_ms)
