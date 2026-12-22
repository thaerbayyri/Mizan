"""Unit tests for offline/live feature extraction parity. Owner: AI-3."""

from __future__ import annotations

from datetime import UTC, datetime

import numpy as np

from bank.common.contracts import Event
from guard.anomaly.features import (
    FEATURES,
    FeatureContext,
    live_features,
    minute_features_from_events,
    record_event,
)


def _ev(eid: str, ts: str, amount: str, ben: str, actor: str, channel: str = "cliq") -> Event:
    return Event(
        event_id=eid,
        payment_id=f"pay-{eid}",
        type="CREATED",
        service_id="payments_svc",
        actor_id=actor,
        op_type="outgoing_transfer",
        channel=channel,  # type: ignore[arg-type]
        amount_jod=amount,
        beneficiary_id=ben,
        account_id="acc-00001",
        ts=ts,
        payload={},
        sig="unsigned",
    )


def test_offline_live_feature_parity(fake_redis) -> None:
    events = [
        _ev("e1", "2026-11-22T09:10:05.000Z", "100.000", "ben-001", "emp-m-001"),
        _ev("e2", "2026-11-22T09:10:25.000Z", "250.000", "ben-002", "emp-m-002", "rtgs"),
        _ev("e3", "2026-11-22T09:10:45.000Z", "150.000", "ben-new-1", "emp-m-001"),
    ]
    ctx = FeatureContext(
        known_beneficiaries={"ben-001", "ben-002"},
        known_op_types_by_service={"payments_svc": {"outgoing_transfer"}},
    )

    df = minute_features_from_events(events, ctx)
    assert list(df.columns) == FEATURES
    assert len(df) == 1
    offline_vec = df.iloc[0].to_numpy(dtype=np.float64)

    for ev in events:
        record_event(ev, fake_redis)
    now = datetime(2026, 11, 22, 9, 10, 59, tzinfo=UTC)
    live_vec = live_features("payments_svc", now, fake_redis, ctx)

    assert np.allclose(offline_vec, live_vec)
