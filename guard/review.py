"""Human review queue rules (dual-reviewer & separation of duties). Owner: SEC-3 (P2-F)."""

from __future__ import annotations

from dataclasses import dataclass, field


class ReviewError(ValueError):
    """Raised when a review action violates separation-of-duties constraints."""


@dataclass
class ReviewItem:
    review_id: int
    payment_id: str
    reason_codes: list[str]
    makers_and_checkers: set[str] = field(default_factory=set)
    approvers: list[str] = field(default_factory=list)
    status: str = "PENDING"

    @property
    def required_approvals(self) -> int:
        return 2 if "SENSITIVE_OP" in self.reason_codes else 1


def apply_review_action(
    item: ReviewItem,
    *,
    reviewer_id: str,
    reviewer_role: str,
    action: str,
) -> str:
    """Validate and apply a reviewer action (``approve`` or ``reject``).

    Returns the resulting item status: ``PENDING`` (awaiting 2nd reviewer),
    ``APPROVED``, or ``REJECTED``.
    """
    if reviewer_role != "reviewer":
        raise ReviewError("Only users with role 'reviewer' may review held items")
    if reviewer_id in item.makers_and_checkers:
        raise ReviewError("Maker or checker of the payment cannot review it")
    if item.status != "PENDING":
        raise ReviewError(f"Review item {item.review_id} is already {item.status}")

    norm_action = action.lower()
    if norm_action == "reject":
        item.status = "REJECTED"
        return item.status
    if norm_action != "approve":
        raise ReviewError(f"Invalid review action: {action!r}")

    if reviewer_id in item.approvers:
        raise ReviewError("Same reviewer cannot approve twice")
    item.approvers.append(reviewer_id)
    if len(item.approvers) >= item.required_approvals:
        item.status = "APPROVED"
    return item.status
