"""Unit tests for guard/reasons.py (P2-E)."""

from __future__ import annotations

from guard import reasons

CONTRACT_CODES = {
    "UNTRUSTED_SOURCE",
    "INCOMPLETE_CHAIN",
    "MAKER_IS_CHECKER",
    "BAD_EVENT_SIGNATURE",
    "DUPLICATE_SIGN_REQUEST",
    "VELOCITY_EXCEEDED",
    "MULTI_CHANNEL_OUTFLOW",
    "SENSITIVE_OP",
    "UNUSUAL_SEQUENCE",
    "STEP_TIMEOUT",
    "NEW_OP_TYPE",
    "NEW_BENEFICIARY_LARGE",
    "OFF_HOURS_LARGE",
    "GUARD_ERROR",
}

APPROVED_EXTRA_CODES = {
    "UNAUTHORIZED_EMITTER",
    "DUAL_APPROVAL_MISSING",
    "CHAIN_MISMATCH",
    "OP_NOT_ALLOWED",
}


def test_all_contract_and_extra_codes_present() -> None:
    missing = (CONTRACT_CODES | APPROVED_EXTRA_CODES) - set(reasons.REASONS.keys())
    assert not missing
    for code, (ar, en) in reasons.REASONS.items():
        assert ar.strip(), f"Empty Arabic text for {code}"
        assert en.strip(), f"Empty English text for {code}"


def test_to_helper_maps_codes() -> None:
    ar, en = reasons.to(["UNTRUSTED_SOURCE", "MAKER_IS_CHECKER"])
    assert len(ar) == 2
    assert len(en) == 2
    assert "مصدر" in ar[0]
    assert "Untrusted" in en[0]
