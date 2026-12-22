"""Unit tests for guard/sensitive_ops.py and guard/review.py (P2-F)."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from bank.common.contracts import AuthorizeRequest
from guard.policies import load_policy
from guard.review import ReviewError, ReviewItem, apply_review_action
from guard.sensitive_ops import HistorySnapshot, check

POLICY = load_policy("guard/policies.yaml")


def _req(op_type: str = "outgoing_transfer", amount: str = "10000.000") -> AuthorizeRequest:
    return AuthorizeRequest(
        payment_id=str(uuid4()),
        op_type=op_type,  # type: ignore[arg-type]
        channel="swift",
        amount_jod=amount,
        service_id="payments_svc",
    )


def test_sensitive_op_detected() -> None:
    codes = check(
        _req("grant_permission"), None, POLICY, now=datetime(2026, 11, 22, 8, 0, tzinfo=UTC)
    )
    assert "SENSITIVE_OP" in codes


def test_new_op_type_and_new_beneficiary_large() -> None:
    hist = HistorySnapshot(
        seen_ops_by_service={"payments_svc": {"outgoing_transfer"}},
        known_beneficiaries={"ben-known"},
        beneficiary_id="ben-brand-new",
    )
    codes = check(
        _req("change_limit", "25000.000"),
        hist,
        POLICY,
        now=datetime(2026, 11, 22, 8, 0, tzinfo=UTC),  # Sun 11:00 Amman (business hours)
    )
    assert "SENSITIVE_OP" in codes
    assert "NEW_OP_TYPE" in codes
    assert "NEW_BENEFICIARY_LARGE" in codes


def test_off_hours_large_detected() -> None:
    # Friday 20:00 Amman (17:00 UTC)
    now = datetime(2026, 11, 20, 17, 0, tzinfo=UTC)
    codes = check(_req("outgoing_transfer", "75000.000"), None, POLICY, now=now)
    assert "OFF_HOURS_LARGE" in codes


def test_review_dual_approval_and_constraints() -> None:
    item = ReviewItem(
        review_id=1,
        payment_id=str(uuid4()),
        reason_codes=["SENSITIVE_OP"],
        makers_and_checkers={"emp-maker"},
    )
    # Maker cannot review own item
    with pytest.raises(ReviewError):
        apply_review_action(
            item, reviewer_id="emp-maker", reviewer_role="reviewer", action="approve"
        )
    # Non-reviewer cannot approve
    with pytest.raises(ReviewError):
        apply_review_action(item, reviewer_id="emp-r1", reviewer_role="maker", action="approve")

    # First reviewer -> still PENDING
    s1 = apply_review_action(item, reviewer_id="emp-r1", reviewer_role="reviewer", action="approve")
    assert s1 == "PENDING"
    # Same reviewer cannot approve twice
    with pytest.raises(ReviewError):
        apply_review_action(item, reviewer_id="emp-r1", reviewer_role="reviewer", action="approve")
    # Second distinct reviewer -> APPROVED
    s2 = apply_review_action(item, reviewer_id="emp-r2", reviewer_role="reviewer", action="approve")
    assert s2 == "APPROVED"
