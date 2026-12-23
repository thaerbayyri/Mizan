"""Pydantic models for the frozen contracts. Owner: SEC-4. See docs/CONTRACTS.md.

Models only: signing logic belongs to SEC-2 (bank/common/signing.py).
"""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

EventType = Literal[
    "CREATED",
    "VALIDATED",
    "APPROVED",
    "LIMIT_CHECKED",
    "SIGN_REQUESTED",
    "SIGNED",
    "SETTLED",
]
OpType = Literal[
    "outgoing_transfer",
    "salary_batch",
    "grant_permission",
    "change_limit",
    "add_beneficiary_bulk",
]
Channel = Literal["swift", "rtgs", "cliq", "payroll"]
Decision = Literal["ALLOW", "HOLD", "BLOCK", "FREEZE"]

_AMOUNT_RE = re.compile(r"^\d+\.\d{3}$")
_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")


def _check_amount(value: str) -> str:
    if not _AMOUNT_RE.match(value):
        raise ValueError("amount_jod must be a decimal string with exactly 3 decimals")
    return value


class Event(BaseModel):
    event_id: str
    payment_id: str
    type: EventType
    service_id: str
    actor_id: str
    op_type: OpType
    channel: Channel
    amount_jod: str
    beneficiary_id: str
    account_id: str
    ts: str
    payload: dict[str, Any] = Field(default_factory=dict)
    sig: str

    @field_validator("amount_jod")
    @classmethod
    def _amount(cls, value: str) -> str:
        return _check_amount(value)

    @field_validator("ts")
    @classmethod
    def _ts(cls, value: str) -> str:
        if not _TS_RE.match(value):
            raise ValueError("ts must be UTC ISO-8601 with milliseconds and Z")
        return value


class AuthorizeRequest(BaseModel):
    payment_id: str
    op_type: OpType
    channel: Channel
    amount_jod: str
    service_id: str
    account_id: str | None = None
    beneficiary_id: str | None = None

    @field_validator("amount_jod")
    @classmethod
    def _amount(cls, value: str) -> str:
        return _check_amount(value)


class AuthorizeResponse(BaseModel):
    decision: Decision
    reason_codes: list[str]
    reasons_ar: list[str]
    reasons_en: list[str]
    risk_score: float
    latency_ms: float


class AnomalyResult(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    is_anomalous: bool
    top_factors: list[str] = Field(default_factory=list, max_length=3)
    model: Literal["markov", "iforest", "combined", "stub", "error"]
