"""Pure payment state-machine and approval-chain verifier. Owner: SEC-2.

See docs/SPEC.md §5.4 and P2-B.
Collects ALL failing reason codes rather than stopping at the first error.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from bank.common.contracts import AuthorizeRequest, Event
from bank.common.signing import verify_event
from guard.policies import Policy


@dataclass(frozen=True)
class Result:
    ok: bool
    reasons: list[str] = field(default_factory=list)


def _add_reason(reasons: list[str], code: str) -> None:
    if code not in reasons:
        reasons.append(code)


def _parse_ts(ts_str: str) -> datetime:
    dt = datetime.fromisoformat(ts_str)
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _check_chain_consistency(
    events: list[Event],
    request: AuthorizeRequest,
    reasons: list[str],
) -> None:
    """Verify amount, channel, beneficiary, account, and op_type match across the chain."""
    first = events[0]
    for ev in events:
        if (
            ev.payment_id != request.payment_id
            or ev.amount_jod != request.amount_jod
            or ev.channel != request.channel
            or ev.op_type != request.op_type
            or ev.beneficiary_id != first.beneficiary_id
            or ev.account_id != first.account_id
            or (request.account_id and ev.account_id != request.account_id)
            or (request.beneficiary_id and ev.beneficiary_id != request.beneficiary_id)
        ):
            _add_reason(reasons, "CHAIN_MISMATCH")
            return


def _check_signatures_and_emitters(
    events: list[Event],
    emitters: Mapping[str, str],
    registry: Mapping[str, Any],
    reasons: list[str],
) -> None:
    for ev in events:
        if not verify_event(ev, registry):
            _add_reason(reasons, "BAD_EVENT_SIGNATURE")
        expected_emitter = emitters.get(ev.type)
        if expected_emitter is not None and ev.service_id != expected_emitter:
            _add_reason(reasons, "UNAUTHORIZED_EMITTER")


def _check_order_and_completeness(
    events: list[Event],
    required_states: list[str],
    dual_required: bool,
    reasons: list[str],
) -> None:
    """Check strict ordering of pre-signing states.

    ``APPROVED`` may appear more than once (dual approval), but all other states
    must appear exactly once and in order. No extra states are allowed after
    ``LIMIT_CHECKED`` (before the guard itself emits ``SIGN_REQUESTED``).
    """
    rank = {state: idx for idx, state in enumerate(required_states)}
    seen_counts: dict[str, int] = {}
    last_rank = -1
    limit_idx = rank.get("LIMIT_CHECKED", len(required_states) - 1)

    for ev in events:
        if ev.type not in rank:
            _add_reason(reasons, "INCOMPLETE_CHAIN")
            continue
        cur_rank = rank[ev.type]
        if cur_rank > limit_idx:
            _add_reason(reasons, "INCOMPLETE_CHAIN")
        if cur_rank < last_rank or cur_rank == last_rank and ev.type != "APPROVED":
            _add_reason(reasons, "INCOMPLETE_CHAIN")
        elif cur_rank == last_rank and ev.type == "APPROVED" and not dual_required:
            # Even when dual approval isn't strictly required, a second approval
            # by a distinct checker is allowed; duplicate count check handles spam.
            pass
        last_rank = max(last_rank, cur_rank)
        seen_counts[ev.type] = seen_counts.get(ev.type, 0) + 1

    max_approved = 2 if dual_required else 1
    for state in required_states:
        count = seen_counts.get(state, 0)
        if state == "APPROVED":
            if count == 0 or count > max_approved:
                _add_reason(reasons, "INCOMPLETE_CHAIN")
        elif count != 1:
            _add_reason(reasons, "INCOMPLETE_CHAIN")


def _check_maker_checker_and_dual(
    events: list[Event],
    maker_checker: bool,
    dual_required: bool,
    reasons: list[str],
) -> None:
    makers = {ev.actor_id for ev in events if ev.type == "CREATED"}
    approvers = [ev.actor_id for ev in events if ev.type == "APPROVED"]

    if maker_checker and any(actor in makers for actor in approvers):
        _add_reason(reasons, "MAKER_IS_CHECKER")

    if dual_required:
        distinct_approvers = {a for a in approvers if a not in makers}
        if len(distinct_approvers) < 2:
            _add_reason(reasons, "DUAL_APPROVAL_MISSING")


def _check_timeouts(
    events: list[Event],
    max_between_s: float,
    max_limit_to_sign_s: float,
    now: datetime,
    reasons: list[str],
) -> None:
    now_utc = now.replace(tzinfo=UTC) if now.tzinfo is None else now.astimezone(UTC)
    parsed = [_parse_ts(ev.ts) for ev in events]

    for prev_ts, cur_ts in itertools.pairwise(parsed):
        delta = (cur_ts - prev_ts).total_seconds()
        if delta > max_between_s or delta < 0:
            _add_reason(reasons, "STEP_TIMEOUT")

    limit_events = [_parse_ts(ev.ts) for ev in events if ev.type == "LIMIT_CHECKED"]
    if limit_events:
        last_limit = max(limit_events)
        elapsed = (now_utc - last_limit).total_seconds()
        if elapsed > max_limit_to_sign_s or elapsed < -5.0:
            _add_reason(reasons, "STEP_TIMEOUT")


def evaluate(
    events: list[Event],
    request: AuthorizeRequest,
    policy: Policy,
    registry: Mapping[str, Any],
    now: datetime | None = None,
) -> Result:
    """Evaluate a payment's event chain against *request*, *policy*, and *registry*.

    Pure function (no I/O). Collects every applicable reason code.
    """
    current_time = now if now is not None else datetime.now(UTC)
    reasons: list[str] = []

    wf = policy.workflows.get(request.op_type)
    if wf is None:
        return Result(ok=False, reasons=["INCOMPLETE_CHAIN"])

    # Guard emits SIGN_REQUESTED only AFTER passing this check.
    required_pre_sign = [s for s in wf.states if s != "SIGN_REQUESTED"]

    if not events:
        return Result(ok=False, reasons=["INCOMPLETE_CHAIN"])

    amount = Decimal(request.amount_jod)
    dual_required = amount > Decimal(str(wf.dual_approval_above_jod))

    _check_signatures_and_emitters(events, wf.emitters, registry, reasons)
    _check_chain_consistency(events, request, reasons)
    _check_order_and_completeness(events, required_pre_sign, dual_required, reasons)
    _check_maker_checker_and_dual(events, wf.maker_checker, dual_required, reasons)
    _check_timeouts(
        events,
        wf.max_seconds_between_steps,
        wf.max_seconds_limit_to_sign,
        current_time,
        reasons,
    )

    return Result(ok=len(reasons) == 0, reasons=reasons)
