"""Shared offline/live feature extraction for IsolationForest (no hot-path pandas). Owner: AI-3.

See docs/TEAM_TASKS.md (AI-3) and P1-H.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

import numpy as np

from bank.common.contracts import Event
from guard.anomaly.tz import BUSINESS_WEEKDAYS, is_business_hours, to_amman

if TYPE_CHECKING:
    import pandas as pd

FEATURES: list[str] = [
    "count",
    "sum_jod",
    "mean_jod",
    "distinct_beneficiaries",
    "new_beneficiaries",
    "new_op_types",
    "distinct_channels",
    "distinct_actors",
    "hour_sin",
    "hour_cos",
    "is_business_day",
]

WINDOW_60S_MS = 60_000
LIVE_WINDOW_TTL_S = 120


@dataclass
class FeatureContext:
    known_beneficiaries: set[str] = field(default_factory=set)
    known_op_types_by_service: dict[str, set[str]] = field(default_factory=dict)


def _parse_ts(ts: str | datetime) -> datetime:
    dt = datetime.fromisoformat(ts) if isinstance(ts, str) else ts
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _compute_vector(
    records: list[dict[str, Any]],
    ref_dt: datetime,
    ctx: FeatureContext | None = None,
) -> np.ndarray:
    """Compute the 11-element feature vector from event dicts in one minute window."""
    local = to_amman(ref_dt)
    hour = local.hour
    angle = (2.0 * math.pi * hour) / 24.0
    hour_sin = math.sin(angle)
    hour_cos = math.cos(angle)
    biz_day = 1.0 if (is_business_hours(ref_dt) or local.weekday() in BUSINESS_WEEKDAYS) else 0.0

    if not records:
        return np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, hour_sin, hour_cos, biz_day])

    count = len(records)
    amounts = [float(Decimal(str(r["amount_jod"]))) for r in records]
    total = sum(amounts)
    mean = total / count
    bens = {str(r["beneficiary_id"]) for r in records}
    channels = {str(r["channel"]) for r in records}
    actors = {str(r["actor_id"]) for r in records}

    new_bens = 0
    new_ops = 0
    if ctx is not None:
        new_bens = sum(1 for b in bens if b not in ctx.known_beneficiaries)
        svc = str(records[0]["service_id"])
        known_ops = ctx.known_op_types_by_service.get(svc, set())
        new_ops = sum(1 for op in {str(r["op_type"]) for r in records} if op not in known_ops)

    return np.array(
        [
            float(count),
            float(total),
            float(mean),
            float(len(bens)),
            float(new_bens),
            float(new_ops),
            float(len(channels)),
            float(len(actors)),
            hour_sin,
            hour_cos,
            biz_day,
        ],
        dtype=np.float64,
    )


def minute_features_from_events(
    events: Iterable[Event],
    ctx: FeatureContext | None = None,
) -> pd.DataFrame:
    """Aggregate events into a DataFrame indexed by ``(service_id, minute)`` (offline only)."""
    import pandas as pd

    buckets: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for ev in events:
        dt = _parse_ts(ev.ts)
        minute_epoch = int(dt.timestamp() // 60) * 60
        key = (ev.service_id, minute_epoch)
        buckets.setdefault(key, []).append(
            {
                "service_id": ev.service_id,
                "amount_jod": ev.amount_jod,
                "beneficiary_id": ev.beneficiary_id,
                "op_type": ev.op_type,
                "channel": ev.channel,
                "actor_id": ev.actor_id,
                "ts": ev.ts,
            }
        )

    rows: list[np.ndarray] = []
    index: list[tuple[str, int]] = []
    for (svc, minute_epoch), recs in sorted(buckets.items()):
        ref_dt = datetime.fromtimestamp(minute_epoch, tz=UTC)
        rows.append(_compute_vector(recs, ref_dt, ctx))
        index.append((svc, minute_epoch))

    mi = pd.MultiIndex.from_tuples(index, names=["service_id", "minute"])
    return pd.DataFrame(rows, index=mi, columns=FEATURES)


def record_event(event: Event, redis_client: Any) -> None:
    """Add *event* to the live 60-second ZSET window ``feat:<service_id>``."""
    key = f"feat:{event.service_id}"
    ts_ms = int(_parse_ts(event.ts).timestamp() * 1000)
    payload = json.dumps(
        {
            "event_id": event.event_id,
            "service_id": event.service_id,
            "amount_jod": event.amount_jod,
            "beneficiary_id": event.beneficiary_id,
            "op_type": event.op_type,
            "channel": event.channel,
            "actor_id": event.actor_id,
        },
        separators=(",", ":"),
        ensure_ascii=False,
    )
    pipe = redis_client.pipeline(transaction=True)
    pipe.zremrangebyscore(key, "-inf", ts_ms - WINDOW_60S_MS)
    pipe.zadd(key, {payload: ts_ms})
    pipe.expire(key, LIVE_WINDOW_TTL_S)
    pipe.execute()


def live_features(
    service_id: str,
    now: datetime | float,
    redis_client: Any,
    ctx: FeatureContext | None = None,
) -> np.ndarray:
    """Compute the 11-element feature vector from the live Redis 60 s window."""
    if isinstance(now, datetime):
        ref_dt = now.replace(tzinfo=UTC) if now.tzinfo is None else now.astimezone(UTC)
    else:
        ref_dt = datetime.fromtimestamp(float(now), tz=UTC)

    now_ms = int(ref_dt.timestamp() * 1000)
    key = f"feat:{service_id}"
    redis_client.zremrangebyscore(key, "-inf", now_ms - WINDOW_60S_MS)
    raw_members: list[str] = redis_client.zrangebyscore(key, now_ms - WINDOW_60S_MS, now_ms)
    records = [json.loads(m) for m in raw_members]
    return _compute_vector(records, ref_dt, ctx)
