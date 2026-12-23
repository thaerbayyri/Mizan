"""Sensitive operation rules (always route to human review / HOLD). Owner: SEC-3 (P2-F).

See docs/SPEC.md §5.6 and P2-F.
Pure function; history store is injected for unit testing without Docker.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from bank.common.contracts import AuthorizeRequest
from guard.policies import Policy


@dataclass
class HistorySnapshot:
    seen_ops_by_service: dict[str, set[str]] = field(default_factory=dict)
    known_beneficiaries: set[str] = field(default_factory=set)
    beneficiary_id: str | None = None


def _is_business_hours(now: datetime, policy: Policy) -> bool:
    bh = policy.sensitive_rules.business_hours
    tz = ZoneInfo(bh.tz)
    now_utc = now.replace(tzinfo=UTC) if now.tzinfo is None else now.astimezone(UTC)
    local = now_utc.astimezone(tz)
    if local.weekday() not in bh.weekday_numbers:
        return False
    cur_hm = local.strftime("%H:%M")
    return bh.start <= cur_hm < bh.end


def check(
    req: AuthorizeRequest,
    history: HistorySnapshot | None,
    policy: Policy,
    now: datetime | None = None,
) -> list[str]:
    """Return list of sensitive-operation reason codes (empty if none triggered)."""
    current = now if now is not None else datetime.now(UTC)
    amount = Decimal(req.amount_jod)
    codes: list[str] = []

    if req.op_type in policy.sensitive_ops:
        codes.append("SENSITIVE_OP")

    if history is not None:
        seen_ops = history.seen_ops_by_service.get(req.service_id)
        if seen_ops is not None and req.op_type not in seen_ops:
            codes.append("NEW_OP_TYPE")

        if (
            history.beneficiary_id
            and history.beneficiary_id not in history.known_beneficiaries
            and amount >= Decimal(str(policy.sensitive_rules.new_beneficiary_large_jod))
        ):
            codes.append("NEW_BENEFICIARY_LARGE")

    if not _is_business_hours(current, policy) and amount >= Decimal(
        str(policy.sensitive_rules.off_hours_large_jod)
    ):
        codes.append("OFF_HOURS_LARGE")

    return codes


def check_for_decision(
    req: AuthorizeRequest,
    ctx: Any,
    policy: Policy,
    now: datetime,
) -> list[str]:
    """Adapter called by ``guard/decision.py``."""
    history = getattr(ctx, "history", None)
    if history is None:
        history = HistorySnapshot(beneficiary_id=getattr(ctx, "beneficiary_id", None))
    elif history.beneficiary_id is None and getattr(ctx, "beneficiary_id", None):
        history = HistorySnapshot(
            seen_ops_by_service=history.seen_ops_by_service,
            known_beneficiaries=history.known_beneficiaries,
            beneficiary_id=ctx.beneficiary_id,
        )
    return check(req, history, policy, now=now)
