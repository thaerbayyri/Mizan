"""Unit tests for the static sliding-window circuit breaker. Owner: SEC-3."""

from __future__ import annotations

from decimal import Decimal

import pytest

from bank.common.contracts import AuthorizeRequest
from guard.circuit_breaker import (
    BreakerLevel,
    CircuitBreaker,
    StaticThresholdsProvider,
    Thresholds,
    WindowMetrics,
    evaluate_windows,
)


class FakeClock:
    def __init__(self, start_ms: int = 1_000_000) -> None:
        self.now = start_ms

    def __call__(self) -> int:
        return self.now

    def advance_ms(self, delta: int) -> None:
        self.now += delta


def _req(pid: str, channel: str = "swift", amount: str = "1000.000") -> AuthorizeRequest:
    return AuthorizeRequest(
        payment_id=pid,
        op_type="outgoing_transfer",
        channel=channel,  # type: ignore[arg-type]
        amount_jod=amount,
        service_id="payments_svc",
    )


def test_evaluate_windows_pure() -> None:
    th = Thresholds(
        per_account_max_jod_60s=Decimal(100),
        per_channel_max_jod_60s=Decimal(200),
        global_max_jod_60s=Decimal(500),
    )
    ok_level, ok_reasons = evaluate_windows(
        WindowMetrics(Decimal(50), 1, Decimal(50), 1, Decimal(50), 1), th
    )
    assert ok_level == BreakerLevel.NORMAL
    assert ok_reasons == []

    hold_level, hold_reasons = evaluate_windows(
        WindowMetrics(Decimal(150), 2, Decimal(150), 2, Decimal(150), 2), th
    )
    assert hold_level == BreakerLevel.HOLD_NEW
    assert "VELOCITY_EXCEEDED" in hold_reasons

    glob_level, _ = evaluate_windows(
        WindowMetrics(Decimal(10), 1, Decimal(10), 1, Decimal(600), 10), th
    )
    assert glob_level == BreakerLevel.GLOBAL_FROZEN


def test_window_expiry_and_escalation_ladder(fake_redis) -> None:
    clock = FakeClock()
    provider = StaticThresholdsProvider(
        Thresholds(
            per_account_max_jod_60s=Decimal(10_000),
            per_channel_max_jod_60s=Decimal(15_000),
            global_max_jod_60s=Decimal(1_000_000),
            channels_simultaneous_alert=3,
        )
    )
    cb = CircuitBreaker(fake_redis, thresholds_provider=provider, clock_ms=clock)

    assert cb.check_and_record(_req("p1", "swift", "8000.000"), account_id="a1").level == (
        BreakerLevel.NORMAL
    )
    # Second payment pushes account sum over 10k -> HOLD_NEW
    t2 = cb.check_and_record(_req("p2", "swift", "3000.000"), account_id="a1")
    assert t2.level == BreakerLevel.HOLD_NEW

    # Third payment within 10 min escalates to CHANNEL_FROZEN for swift
    t3 = cb.check_and_record(_req("p3", "swift", "500.000"), account_id="a1")
    assert t3.level == BreakerLevel.CHANNEL_FROZEN

    # Frozen channel blocks only swift, not cliq
    assert cb.check_and_record(_req("p4", "swift", "100.000"), account_id="a2").level == (
        BreakerLevel.CHANNEL_FROZEN
    )
    assert cb.check_and_record(_req("p5", "cliq", "100.000"), account_id="a2").level == (
        BreakerLevel.NORMAL
    )

    # After reset, window expiry clears old volume
    assert cb.reset("op-1") == "pending"
    with pytest.raises(ValueError, match="distinct"):
        cb.reset("op-1")
    assert cb.reset("op-2") == "reset"

    clock.advance_ms(61_000)
    assert cb.check_and_record(_req("p6", "swift", "8000.000"), account_id="a1").level == (
        BreakerLevel.NORMAL
    )


def test_three_channel_simultaneous_global_freeze(fake_redis) -> None:
    clock = FakeClock()
    provider = StaticThresholdsProvider(
        Thresholds(
            per_account_max_jod_60s=Decimal(50_000),
            per_channel_max_jod_60s=Decimal(5_000),
            global_max_jod_60s=Decimal(1_000_000),
            channels_simultaneous_alert=3,
        )
    )
    cb = CircuitBreaker(fake_redis, thresholds_provider=provider, clock_ms=clock)

    assert cb.check_and_record(_req("c1", "swift", "6000.000"), account_id="a1").level == (
        BreakerLevel.HOLD_NEW
    )
    assert cb.check_and_record(_req("c2", "rtgs", "6000.000"), account_id="a2").level == (
        BreakerLevel.HOLD_NEW
    )
    t3 = cb.check_and_record(_req("c3", "cliq", "6000.000"), account_id="a3")
    assert t3.level == BreakerLevel.GLOBAL_FROZEN
    assert "MULTI_CHANNEL_OUTFLOW" in t3.reason_codes
