"""Unit tests for guard/policies.py (P2-B)."""

from __future__ import annotations

from pathlib import Path

import pytest

from guard.policies import PolicyError, load_policy


def test_load_default_policies_yaml() -> None:
    policy = load_policy("guard/policies.yaml")
    assert "outgoing_transfer" in policy.workflows
    assert "salary_batch" in policy.workflows
    assert policy.workflows["outgoing_transfer"].dual_approval_above_jod == 50000
    assert "grant_permission" in policy.sensitive_ops
    assert policy.sensitive_rules.business_hours.tz == "Asia/Amman"
    assert policy.sensitive_rules.business_hours.weekday_numbers == {6, 0, 1, 2, 3}


def test_missing_policy_raises() -> None:
    with pytest.raises(PolicyError, match="not found"):
        load_policy("does/not/exist.yaml")


def test_invalid_duplicate_states_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        """
workflows:
  outgoing_transfer:
    states: [CREATED, CREATED, APPROVED]
    emitters: {CREATED: payments_svc, APPROVED: approvals_svc}
    dual_approval_above_jod: 50000
    max_seconds_limit_to_sign: 300
services:
  payments_svc: {allowed_ops: [outgoing_transfer], channels: [swift]}
circuit_breaker:
  windows_seconds: [60]
  per_account_max_jod_60s: 100
  per_channel_max_jod_60s: 200
  global_max_jod_60s: 300
sensitive_rules:
  new_beneficiary_large_jod: 100
  off_hours_large_jod: 100
  business_hours: {days: [sun], start: "08:00", end: "16:00", tz: Asia/Amman}
""",
        encoding="utf-8",
    )
    with pytest.raises(PolicyError, match="unique"):
        load_policy(bad)


def test_unknown_emitter_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        """
workflows:
  outgoing_transfer:
    states: [CREATED, APPROVED]
    emitters: {CREATED: ghost_svc, APPROVED: approvals_svc}
    dual_approval_above_jod: 50000
    max_seconds_limit_to_sign: 300
services:
  payments_svc: {allowed_ops: [outgoing_transfer], channels: [swift]}
circuit_breaker:
  windows_seconds: [60]
  per_account_max_jod_60s: 100
  per_channel_max_jod_60s: 200
  global_max_jod_60s: 300
sensitive_rules:
  new_beneficiary_large_jod: 100
  off_hours_large_jod: 100
  business_hours: {days: [sun], start: "08:00", end: "16:00", tz: Asia/Amman}
""",
        encoding="utf-8",
    )
    with pytest.raises(PolicyError, match="not a known service"):
        load_policy(bad)


def test_negative_limit_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        """
workflows:
  outgoing_transfer:
    states: [CREATED, APPROVED]
    emitters: {CREATED: payments_svc, APPROVED: approvals_svc}
    dual_approval_above_jod: -10
    max_seconds_limit_to_sign: 300
services:
  payments_svc: {allowed_ops: [outgoing_transfer], channels: [swift]}
circuit_breaker:
  windows_seconds: [60]
  per_account_max_jod_60s: 100
  per_channel_max_jod_60s: 200
  global_max_jod_60s: 300
sensitive_rules:
  new_beneficiary_large_jod: 100
  off_hours_large_jod: 100
  business_hours: {days: [sun], start: "08:00", end: "16:00", tz: Asia/Amman}
""",
        encoding="utf-8",
    )
    with pytest.raises(PolicyError):
        load_policy(bad)


def test_bad_business_hours_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        """
workflows:
  outgoing_transfer:
    states: [CREATED, APPROVED]
    emitters: {CREATED: payments_svc, APPROVED: approvals_svc}
    dual_approval_above_jod: 50000
    max_seconds_limit_to_sign: 300
services:
  payments_svc: {allowed_ops: [outgoing_transfer], channels: [swift]}
circuit_breaker:
  windows_seconds: [60]
  per_account_max_jod_60s: 100
  per_channel_max_jod_60s: 200
  global_max_jod_60s: 300
sensitive_rules:
  new_beneficiary_large_jod: 100
  off_hours_large_jod: 100
  business_hours: {days: [sun], start: "17:00", end: "08:00", tz: Asia/Amman}
""",
        encoding="utf-8",
    )
    with pytest.raises(PolicyError, match="start"):
        load_policy(bad)
