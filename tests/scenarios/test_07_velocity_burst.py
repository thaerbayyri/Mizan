"""Scenario 07: Dynamic velocity burst triggers HOLD_NEW -> CHANNEL_FROZEN -> GLOBAL_FROZEN."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import fakeredis
import pytest

from bank.common.contracts import AuthorizeRequest
from guard.circuit_breaker import (
    BreakerLevel,
    CircuitBreaker,
    DynamicThresholdsProvider,
    Thresholds,
)


@pytest.mark.scenario
def test_07_dynamic_velocity_burst_escalates_and_freezes() -> None:
    now_ms = int(datetime(2026, 11, 22, 7, 10, 0, tzinfo=UTC).timestamp() * 1000)  # Sun 10:10 Amman
    provider = DynamicThresholdsProvider(
        "guard/anomaly/models/baselines.json",
        fallback=Thresholds(
            per_account_max_jod_60s=Decimal(100_000),
            per_channel_max_jod_60s=Decimal(250_000),
            global_max_jod_60s=Decimal(1_000_000),
            channels_simultaneous_alert=3,
        ),
        k_std=4.0,
    )
    caps = provider.get("swift", now_ms)
    assert caps.per_channel_max_jod_60s > Decimal(0)

    r = fakeredis.FakeRedis(decode_responses=True)
    cb = CircuitBreaker(r, thresholds_provider=provider, clock_ms=lambda: now_ms)

    def _req(amount: str) -> AuthorizeRequest:
        return AuthorizeRequest(
            payment_id=str(uuid4()),
            op_type="outgoing_transfer",
            channel="swift",
            amount_jod=amount,
            service_id="payments_svc",
        )

    # First breach above per-account cap -> HOLD_NEW
    t1 = cb.check_and_record(_req("120000.000"), account_id="acc-burst")
    assert t1.level == BreakerLevel.HOLD_NEW
    assert "VELOCITY_EXCEEDED" in t1.reason_codes

    # Second breach within 10 min -> CHANNEL_FROZEN
    t2 = cb.check_and_record(_req("120000.000"), account_id="acc-burst")
    assert t2.level == BreakerLevel.CHANNEL_FROZEN

    # Subsequent request on frozen channel stays frozen immediately
    t3 = cb.check_and_record(_req("500.000"), account_id="acc-other")
    assert t3.level == BreakerLevel.CHANNEL_FROZEN

    # Multi-channel simultaneous breach across 3 channels -> GLOBAL_FROZEN (MULTI_CHANNEL_OUTFLOW)
    r_multi = fakeredis.FakeRedis(decode_responses=True)
    cb_multi = CircuitBreaker(r_multi, thresholds_provider=provider, clock_ms=lambda: now_ms)
    for ch in ("swift", "rtgs"):
        req_ch = AuthorizeRequest(
            payment_id=str(uuid4()),
            op_type="outgoing_transfer",
            channel=ch,  # type: ignore[arg-type]
            amount_jod="120000.000",
            service_id="payments_svc",
        )
        cb_multi.check_and_record(req_ch, account_id=f"acc-{ch}")
    req_third = AuthorizeRequest(
        payment_id=str(uuid4()),
        op_type="outgoing_transfer",
        channel="cliq",
        amount_jod="120000.000",
        service_id="payments_svc",
    )
    t_global = cb_multi.check_and_record(req_third, account_id="acc-cliq")
    assert t_global.level == BreakerLevel.GLOBAL_FROZEN
    assert "MULTI_CHANNEL_OUTFLOW" in t_global.reason_codes
