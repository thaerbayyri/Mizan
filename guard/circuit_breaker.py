"""Sliding-window circuit breaker with static thresholds (Phase 1). Owner: SEC-3.

See docs/SPEC.md §5.5 and P1-E.
Dynamic baselines plug into the ``ThresholdsProvider`` protocol in Phase 3.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import IntEnum
from pathlib import Path
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from bank.common.contracts import AuthorizeRequest


class BreakerLevel(IntEnum):
    NORMAL = 0
    HOLD_NEW = 1
    CHANNEL_FROZEN = 2
    GLOBAL_FROZEN = 3


WINDOW_60S_MS = 60_000
WINDOW_600S_MS = 600_000
BREAKER_STATE_KEY = "breaker:state"
RESET_TTL_SECONDS = 600


@dataclass(frozen=True)
class Thresholds:
    per_account_max_jod_60s: Decimal = Decimal(100_000)
    per_channel_max_jod_60s: Decimal = Decimal(250_000)
    global_max_jod_60s: Decimal = Decimal(1_000_000)
    channels_simultaneous_alert: int = 3


class ThresholdsProvider(Protocol):
    def get(self, channel: str, now_ms: int) -> Thresholds: ...


class StaticThresholdsProvider:
    """Default Phase 1 thresholds provider backed by fixed policy limits."""

    def __init__(self, thresholds: Thresholds | None = None) -> None:
        self._thresholds = thresholds or Thresholds()

    def get(self, channel: str, now_ms: int) -> Thresholds:
        del channel, now_ms
        return self._thresholds


class DynamicThresholdsProvider:
    """Phase 3 provider computing hourly caps from ``baselines.json``.

    Formula: ``max(floor, sum_mean + k * sum_std)`` using Asia/Amman hour.
    Falls back to *fallback* static thresholds for missing channels or hours.
    """

    def __init__(
        self,
        baselines_path: str | Path = "guard/anomaly/models/baselines.json",
        *,
        fallback: Thresholds | None = None,
        k_std: float = 4.0,
        tz_name: str = "Asia/Amman",
    ) -> None:
        self._fallback = fallback or Thresholds()
        self._k_std = Decimal(str(k_std))
        self._tz = ZoneInfo(tz_name)
        self._baselines: dict[str, Any] = {}
        path = Path(baselines_path)
        if path.is_file():
            self._baselines = json.loads(path.read_text(encoding="utf-8"))

    def _cap(self, stats: dict[str, Any] | None, fallback_cap: Decimal) -> Decimal:
        if not stats:
            return fallback_cap
        mean = Decimal(str(stats.get("sum_mean", 0.0)))
        std = Decimal(str(stats.get("sum_std", 0.0)))
        dynamic = mean + self._k_std * std
        # Avoid zero cap during completely idle nights; keep dynamic cap active.
        if dynamic <= 0:
            return fallback_cap
        return dynamic

    def get(self, channel: str, now_ms: int) -> Thresholds:
        hour_key = str(datetime.fromtimestamp(now_ms / 1000.0, tz=UTC).astimezone(self._tz).hour)
        ch_stats = self._baselines.get("per_channel", {}).get(channel, {}).get(hour_key)
        glob_stats = self._baselines.get("global", {}).get(hour_key)
        return Thresholds(
            per_account_max_jod_60s=self._fallback.per_account_max_jod_60s,
            per_channel_max_jod_60s=self._cap(ch_stats, self._fallback.per_channel_max_jod_60s),
            global_max_jod_60s=self._cap(glob_stats, self._fallback.global_max_jod_60s),
            channels_simultaneous_alert=self._fallback.channels_simultaneous_alert,
        )


@dataclass(frozen=True)
class WindowMetrics:
    account_sum_60s: Decimal
    account_count_60s: int
    channel_sum_60s: Decimal
    channel_count_60s: int
    global_sum_60s: Decimal
    global_count_60s: int
    account_sum_600s: Decimal = Decimal(0)
    channel_sum_600s: Decimal = Decimal(0)
    global_sum_600s: Decimal = Decimal(0)


@dataclass(frozen=True)
class Trip:
    level: BreakerLevel
    reason_codes: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)


def evaluate_windows(
    metrics: WindowMetrics, thresholds: Thresholds
) -> tuple[BreakerLevel, list[str]]:
    """Pure decision function evaluating sliding-window metrics against thresholds."""
    reasons: list[str] = []
    breached = False
    if metrics.account_sum_60s > thresholds.per_account_max_jod_60s:
        breached = True
        reasons.append("VELOCITY_EXCEEDED")
    if metrics.channel_sum_60s > thresholds.per_channel_max_jod_60s:
        breached = True
        if "VELOCITY_EXCEEDED" not in reasons:
            reasons.append("VELOCITY_EXCEEDED")
    if metrics.global_sum_60s > thresholds.global_max_jod_60s:
        return BreakerLevel.GLOBAL_FROZEN, ["VELOCITY_EXCEEDED"]
    if breached:
        return BreakerLevel.HOLD_NEW, reasons
    return BreakerLevel.NORMAL, []


def _sum_zset(client: Any, key: str) -> tuple[Decimal, int]:
    members: list[str] = client.zrange(key, 0, -1)
    total = Decimal(0)
    for member in members:
        try:
            _pid, amt = member.rsplit(":", 1)
            total += Decimal(amt)
        except (ValueError, ArithmeticError):
            total += Decimal(0)
    return total, len(members)


def _default_clock_ms() -> int:
    return int(time.time() * 1000)


class CircuitBreaker:
    """Redis-backed sliding-window circuit breaker with escalation & two-person reset."""

    def __init__(
        self,
        redis_client: Any,
        *,
        thresholds_provider: ThresholdsProvider | None = None,
        clock_ms: Callable[[], int] = _default_clock_ms,
    ) -> None:
        self._r = redis_client
        self._provider = thresholds_provider or StaticThresholdsProvider()
        self._clock_ms = clock_ms

    def _load_state(self) -> dict[str, Any]:
        raw = self._r.get(BREAKER_STATE_KEY)
        if not raw:
            return {"global_frozen": False, "frozen_channels": {}, "hold_channels": {}}
        return json.loads(raw)

    def _save_state(self, state: dict[str, Any]) -> None:
        self._r.set(BREAKER_STATE_KEY, json.dumps(state))

    def state(self) -> dict[str, Any]:
        return self._load_state()

    def check_and_record(
        self,
        req: AuthorizeRequest,
        *,
        account_id: str | None = None,
    ) -> Trip:
        now_ms = self._clock_ms()
        acc = account_id or req.service_id
        ch = req.channel
        amount = Decimal(req.amount_jod)
        thresholds = self._provider.get(ch, now_ms)

        # Fail fast if already globally frozen or this channel is frozen.
        st = self._load_state()
        if st.get("global_frozen"):
            return Trip(
                level=BreakerLevel.GLOBAL_FROZEN,
                reason_codes=["MULTI_CHANNEL_OUTFLOW"],
                metrics={"channel": ch},
            )
        if ch in st.get("frozen_channels", {}):
            return Trip(
                level=BreakerLevel.CHANNEL_FROZEN,
                reason_codes=["VELOCITY_EXCEEDED"],
                metrics={"channel": ch},
            )

        member = f"{req.payment_id}:{amount:.3f}"
        k_acc = f"cb:acc:{acc}"
        k_ch = f"cb:ch:{ch}"
        k_glob = "cb:global"
        k_breach_ch = "cb:breached_channels"
        k_ch_trips = f"cb:trips:{ch}"

        cutoff_60s = now_ms - WINDOW_60S_MS
        cutoff_600s = now_ms - WINDOW_600S_MS

        # Atomic check+record pipeline (trim -> add -> read).
        pipe = self._r.pipeline(transaction=True)
        for key in (k_acc, k_ch, k_glob):
            pipe.zremrangebyscore(key, "-inf", cutoff_600s)
            pipe.zadd(key, {member: now_ms})
        pipe.execute()

        # Trim 60 s views separately via zrangebyscore counts/sums.
        acc_60s = self._sum_since(k_acc, cutoff_60s)
        ch_60s = self._sum_since(k_ch, cutoff_60s)
        glob_60s = self._sum_since(k_glob, cutoff_60s)
        acc_600s = _sum_zset(self._r, k_acc)
        ch_600s = _sum_zset(self._r, k_ch)
        glob_600s = _sum_zset(self._r, k_glob)

        metrics = WindowMetrics(
            account_sum_60s=acc_60s[0],
            account_count_60s=acc_60s[1],
            channel_sum_60s=ch_60s[0],
            channel_count_60s=ch_60s[1],
            global_sum_60s=glob_60s[0],
            global_count_60s=glob_60s[1],
            account_sum_600s=acc_600s[0],
            channel_sum_600s=ch_600s[0],
            global_sum_600s=glob_600s[0],
        )

        level, reasons = evaluate_windows(metrics, thresholds)
        metrics_dict = {
            "account_sum_60s": f"{metrics.account_sum_60s:.3f}",
            "channel_sum_60s": f"{metrics.channel_sum_60s:.3f}",
            "global_sum_60s": f"{metrics.global_sum_60s:.3f}",
            "channel": ch,
        }

        if level == BreakerLevel.GLOBAL_FROZEN:
            st["global_frozen"] = True
            self._save_state(st)
            return Trip(
                level=BreakerLevel.GLOBAL_FROZEN, reason_codes=reasons, metrics=metrics_dict
            )

        if level == BreakerLevel.HOLD_NEW:
            # Record channel breach for multi-channel simultaneous alert (60 s)
            self._r.zremrangebyscore(k_breach_ch, "-inf", cutoff_60s)
            self._r.zadd(k_breach_ch, {ch: now_ms})
            simultaneous = int(self._r.zcard(k_breach_ch))
            if simultaneous >= thresholds.channels_simultaneous_alert:
                st["global_frozen"] = True
                self._save_state(st)
                return Trip(
                    level=BreakerLevel.GLOBAL_FROZEN,
                    reason_codes=["MULTI_CHANNEL_OUTFLOW"],
                    metrics={**metrics_dict, "simultaneous_channels": simultaneous},
                )

            # Escalation: first breach -> HOLD_NEW; second breach within 10 min -> CHANNEL_FROZEN
            self._r.zremrangebyscore(k_ch_trips, "-inf", cutoff_600s)
            self._r.zadd(k_ch_trips, {f"{req.payment_id}:{now_ms}": now_ms})
            trip_count = int(self._r.zcard(k_ch_trips))
            if trip_count >= 2:
                st.setdefault("frozen_channels", {})[ch] = now_ms
                self._save_state(st)
                return Trip(
                    level=BreakerLevel.CHANNEL_FROZEN,
                    reason_codes=["VELOCITY_EXCEEDED"],
                    metrics={**metrics_dict, "trip_count_600s": trip_count},
                )
            st.setdefault("hold_channels", {})[ch] = now_ms
            self._save_state(st)
            return Trip(level=BreakerLevel.HOLD_NEW, reason_codes=reasons, metrics=metrics_dict)

        return Trip(level=BreakerLevel.NORMAL, reason_codes=[], metrics=metrics_dict)

    def _sum_since(self, key: str, min_score_ms: int) -> tuple[Decimal, int]:
        members: list[str] = self._r.zrangebyscore(key, min_score_ms, "+inf")
        total = Decimal(0)
        for member in members:
            try:
                _pid, amt = member.rsplit(":", 1)
                total += Decimal(amt)
            except (ValueError, ArithmeticError):
                total += Decimal(0)
        return total, len(members)

    def reset(self, operator_id: str) -> str:
        """Two-person reset: two distinct operators within 10 minutes."""
        now_ms = self._clock_ms()
        reset_key = "breaker:reset_pending"
        raw = self._r.get(reset_key)
        if not raw:
            self._r.set(
                reset_key,
                json.dumps({"operator_id": operator_id, "ts_ms": now_ms}),
                ex=RESET_TTL_SECONDS,
            )
            return "pending"

        pending = json.loads(raw)
        if pending["operator_id"] == operator_id:
            raise ValueError("Reset requires two distinct operators")
        if now_ms - int(pending["ts_ms"]) > WINDOW_600S_MS:
            self._r.set(
                reset_key,
                json.dumps({"operator_id": operator_id, "ts_ms": now_ms}),
                ex=RESET_TTL_SECONDS,
            )
            return "pending"

        # Two distinct operators confirmed -> clear frozen state and pending token.
        self._r.delete(reset_key)
        self._save_state({"global_frozen": False, "frozen_channels": {}, "hold_channels": {}})
        return "reset"
