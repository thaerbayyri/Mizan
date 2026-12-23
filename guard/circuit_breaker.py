"""Sliding-window circuit breaker with static/dynamic thresholds. Owner: SEC-3.

See docs/SPEC.md §5.5, P1-E, and P3-D.
Uses atomic Redis hashes/keys with TTLs and scope-aware two-person reset.
"""

from __future__ import annotations

import json
import os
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
KEY_TTL_SECONDS = 660
RESET_TTL_SECONDS = 600

BREAKER_GLOBAL_KEY = "breaker:global_frozen"
BREAKER_FROZEN_CH_KEY = "breaker:frozen_channels"
BREAKER_HOLD_CH_KEY = "breaker:hold_channels"
BREAKER_CUTOFF_KEY = "breaker:cutoffs"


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

    Formula: ``min(static_cap, sum_mean + k * sum_std)`` using Asia/Amman hour
    (or ``GUARD_HOUR_OVERRIDE`` when set). Falls back to static caps if missing.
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
        if dynamic <= 0:
            return fallback_cap
        return min(fallback_cap, dynamic)

    def _resolve_hour_key(self, now_ms: int) -> str:
        override = os.getenv("GUARD_HOUR_OVERRIDE")
        if override is not None and override.strip().isdigit():
            hour = int(override.strip())
            if 0 <= hour <= 23:
                return str(hour)
        return str(datetime.fromtimestamp(now_ms / 1000.0, tz=UTC).astimezone(self._tz).hour)

    def get(self, channel: str, now_ms: int) -> Thresholds:
        hour_key = self._resolve_hour_key(now_ms)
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


def _default_clock_ms() -> int:
    return int(time.time() * 1000)


class CircuitBreaker:
    """Redis-backed sliding-window circuit breaker with atomic state & two-person reset."""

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

    def state(self) -> dict[str, Any]:
        global_frozen = self._r.get(BREAKER_GLOBAL_KEY) == "1"
        raw_frozen = self._r.hgetall(BREAKER_FROZEN_CH_KEY) or {}
        raw_hold = self._r.hgetall(BREAKER_HOLD_CH_KEY) or {}
        return {
            "global_frozen": global_frozen,
            "frozen_channels": {str(k): int(v) for k, v in raw_frozen.items()},
            "hold_channels": {str(k): int(v) for k, v in raw_hold.items()},
        }

    def _effective_cutoff(self, scope: str, default_cutoff_ms: int) -> int:
        raw_global = self._r.hget(BREAKER_CUTOFF_KEY, "global")
        raw_scope = self._r.hget(BREAKER_CUTOFF_KEY, scope)
        cutoff = default_cutoff_ms
        if raw_global is not None:
            cutoff = max(cutoff, int(raw_global))
        if raw_scope is not None:
            cutoff = max(cutoff, int(raw_scope))
        return cutoff

    def check_and_record(
        self,
        req: AuthorizeRequest,
        *,
        account_id: str | None = None,
    ) -> Trip:
        now_ms = self._clock_ms()
        acc = account_id or req.account_id or req.service_id
        ch = req.channel
        amount = Decimal(req.amount_jod)
        thresholds = self._provider.get(ch, now_ms)

        # Fail fast if already globally frozen or this channel is frozen.
        if self._r.get(BREAKER_GLOBAL_KEY) == "1":
            return Trip(
                level=BreakerLevel.GLOBAL_FROZEN,
                reason_codes=["MULTI_CHANNEL_OUTFLOW"],
                metrics={"channel": ch},
            )
        if self._r.hexists(BREAKER_FROZEN_CH_KEY, ch):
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

        cutoff_60s = self._effective_cutoff(ch, now_ms - WINDOW_60S_MS)
        cutoff_600s = self._effective_cutoff(ch, now_ms - WINDOW_600S_MS)

        # Atomic trim -> add -> expire pipeline (prevents unbounded memory growth).
        pipe = self._r.pipeline(transaction=True)
        for key in (k_acc, k_ch, k_glob):
            pipe.zremrangebyscore(key, "-inf", cutoff_600s)
            pipe.zadd(key, {member: now_ms})
            pipe.expire(key, KEY_TTL_SECONDS)
        pipe.execute()

        acc_60s = self._sum_since(k_acc, cutoff_60s)
        ch_60s = self._sum_since(k_ch, cutoff_60s)
        glob_60s = self._sum_since(k_glob, self._effective_cutoff("global", now_ms - WINDOW_60S_MS))

        metrics = WindowMetrics(
            account_sum_60s=acc_60s[0],
            account_count_60s=acc_60s[1],
            channel_sum_60s=ch_60s[0],
            channel_count_60s=ch_60s[1],
            global_sum_60s=glob_60s[0],
            global_count_60s=glob_60s[1],
        )

        level, reasons = evaluate_windows(metrics, thresholds)
        metrics_dict = {
            "account_sum_60s": f"{metrics.account_sum_60s:.3f}",
            "channel_sum_60s": f"{metrics.channel_sum_60s:.3f}",
            "global_sum_60s": f"{metrics.global_sum_60s:.3f}",
            "channel": ch,
        }

        if level == BreakerLevel.GLOBAL_FROZEN:
            self._r.set(BREAKER_GLOBAL_KEY, "1")
            return Trip(
                level=BreakerLevel.GLOBAL_FROZEN, reason_codes=reasons, metrics=metrics_dict
            )

        if level == BreakerLevel.HOLD_NEW:
            # Record channel breach for multi-channel simultaneous alert (60 s)
            pipe = self._r.pipeline(transaction=True)
            pipe.zremrangebyscore(k_breach_ch, "-inf", cutoff_60s)
            pipe.zadd(k_breach_ch, {ch: now_ms})
            pipe.expire(k_breach_ch, KEY_TTL_SECONDS)
            pipe.zcard(k_breach_ch)
            simultaneous = int(pipe.execute()[-1])
            if simultaneous >= thresholds.channels_simultaneous_alert:
                self._r.set(BREAKER_GLOBAL_KEY, "1")
                return Trip(
                    level=BreakerLevel.GLOBAL_FROZEN,
                    reason_codes=["MULTI_CHANNEL_OUTFLOW"],
                    metrics={**metrics_dict, "simultaneous_channels": simultaneous},
                )

            # Escalation: first breach -> HOLD_NEW; second breach within 10 min -> CHANNEL_FROZEN
            pipe = self._r.pipeline(transaction=True)
            pipe.zremrangebyscore(k_ch_trips, "-inf", cutoff_600s)
            pipe.zadd(k_ch_trips, {f"{req.payment_id}:{now_ms}": now_ms})
            pipe.expire(k_ch_trips, KEY_TTL_SECONDS)
            pipe.zcard(k_ch_trips)
            trip_count = int(pipe.execute()[-1])
            if trip_count >= 2:
                self._r.hset(BREAKER_FROZEN_CH_KEY, ch, str(now_ms))
                return Trip(
                    level=BreakerLevel.CHANNEL_FROZEN,
                    reason_codes=["VELOCITY_EXCEEDED"],
                    metrics={**metrics_dict, "trip_count_600s": trip_count},
                )
            self._r.hset(BREAKER_HOLD_CH_KEY, ch, str(now_ms))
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

    def reset(self, operator_id: str, scope: str = "global") -> str:
        """Two-person reset: two distinct operators on the same *scope* within 10 minutes."""
        norm_scope = scope.strip().lower() or "global"
        now_ms = self._clock_ms()
        reset_key = f"breaker:reset_pending:{norm_scope}"
        payload = json.dumps({"operator_id": operator_id, "ts_ms": now_ms, "scope": norm_scope})

        # Atomically claim first operator slot if none exists.
        if self._r.set(reset_key, payload, nx=True, ex=RESET_TTL_SECONDS):
            return "pending"

        raw = self._r.get(reset_key)
        if not raw:
            self._r.set(reset_key, payload, ex=RESET_TTL_SECONDS)
            return "pending"

        pending = json.loads(raw)
        if pending["operator_id"] == operator_id:
            raise ValueError("Reset requires two distinct operators")
        if now_ms - int(pending["ts_ms"]) > WINDOW_600S_MS:
            self._r.set(reset_key, payload, ex=RESET_TTL_SECONDS)
            return "pending"

        # Two distinct operators confirmed on the same scope -> reset atomically.
        pipe = self._r.pipeline(transaction=True)
        pipe.delete(reset_key)
        if norm_scope == "global":
            pipe.delete(
                BREAKER_GLOBAL_KEY,
                BREAKER_FROZEN_CH_KEY,
                BREAKER_HOLD_CH_KEY,
                "cb:breached_channels",
                "cb:global",
            )
            pipe.hset(BREAKER_CUTOFF_KEY, "global", str(now_ms + 1))
        else:
            pipe.hdel(BREAKER_FROZEN_CH_KEY, norm_scope)
            pipe.hdel(BREAKER_HOLD_CH_KEY, norm_scope)
            pipe.zrem("cb:breached_channels", norm_scope)
            pipe.delete(f"cb:trips:{norm_scope}", f"cb:ch:{norm_scope}")
            pipe.hset(BREAKER_CUTOFF_KEY, norm_scope, str(now_ms + 1))
        pipe.execute()
        return "reset"
