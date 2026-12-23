"""Pydantic v2 policy loader and validator for ``guard/policies.yaml``. Owner: SEC-2.

See docs/SPEC.md §5.10 and P2-B.
The guard refuses to start if policy validation fails.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
_VALID_DAYS = frozenset({"mon", "tue", "wed", "thu", "fri", "sat", "sun"})
_DAY_MAP = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


class PolicyError(ValueError):
    """Raised when ``policies.yaml`` is missing, unparseable, or invalid."""


class WorkflowPolicy(BaseModel):
    states: list[str]
    emitters: dict[str, str]
    maker_checker: bool = True
    dual_approval_above_jod: float = Field(gt=0)
    max_seconds_between_steps: float = Field(default=3600.0, gt=0)
    max_seconds_limit_to_sign: float = Field(gt=0)

    @field_validator("states")
    @classmethod
    def _validate_states(cls, value: list[str]) -> list[str]:
        if len(value) < 2:
            raise ValueError("workflow states must contain at least 2 states")
        if len(value) != len(set(value)):
            raise ValueError("workflow states must be unique")
        return value


class ServicePolicy(BaseModel):
    allowed_ops: list[str] = Field(default_factory=list)
    channels: list[str] = Field(default_factory=list)


class CircuitBreakerPolicy(BaseModel):
    windows_seconds: list[int] = Field(min_length=1)
    per_account_max_jod_60s: float = Field(gt=0)
    per_channel_max_jod_60s: float = Field(gt=0)
    global_max_jod_60s: float = Field(gt=0)
    dynamic_k_std: float = Field(default=4.0, gt=0)
    channels_simultaneous_alert: int = Field(default=3, gt=0)

    @field_validator("windows_seconds")
    @classmethod
    def _positive_windows(cls, value: list[int]) -> list[int]:
        if any(w <= 0 for w in value):
            raise ValueError("windows_seconds must all be > 0")
        return value


class BusinessHoursPolicy(BaseModel):
    days: list[str] = Field(min_length=1)
    start: str
    end: str
    tz: str = "Asia/Amman"

    @field_validator("days")
    @classmethod
    def _validate_days(cls, value: list[str]) -> list[str]:
        lowered = [d.lower() for d in value]
        invalid = [d for d in lowered if d not in _VALID_DAYS]
        if invalid:
            raise ValueError(f"Invalid business hour day(s): {invalid}")
        return lowered

    @field_validator("start", "end")
    @classmethod
    def _validate_time(cls, value: str) -> str:
        if not _TIME_RE.match(value):
            raise ValueError(f"Time must be HH:MM (24h), got {value!r}")
        return value

    @field_validator("tz")
    @classmethod
    def _validate_tz(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unknown timezone: {value!r}") from exc
        return value

    @model_validator(mode="after")
    def _start_before_end(self) -> BusinessHoursPolicy:
        if self.start >= self.end:
            raise ValueError(f"business_hours start ({self.start}) must be before end ({self.end})")
        return self

    @property
    def weekday_numbers(self) -> frozenset[int]:
        """Return Python ``datetime.weekday()`` integers (Mon=0..Sun=6)."""
        return frozenset(_DAY_MAP[d] for d in self.days)


class SensitiveRulesPolicy(BaseModel):
    new_beneficiary_large_jod: float = Field(gt=0)
    off_hours_large_jod: float = Field(gt=0)
    business_hours: BusinessHoursPolicy


class AnomalyPolicy(BaseModel):
    enabled: bool = True
    thresholds_file: str = "guard/anomaly/models/thresholds.json"


class Policy(BaseModel):
    workflows: dict[str, WorkflowPolicy]
    services: dict[str, ServicePolicy]
    circuit_breaker: CircuitBreakerPolicy
    sensitive_ops: list[str] = Field(default_factory=list)
    sensitive_rules: SensitiveRulesPolicy
    anomaly: AnomalyPolicy = Field(default_factory=AnomalyPolicy)

    @model_validator(mode="after")
    def _validate_emitters_known(self) -> Policy:
        # Workflow emitters may include dedicated approval/limits services that
        # do not initiate payments directly (so they may not appear in `services`).
        known_services = set(self.services.keys()) | {"approvals_svc", "limits_svc"}
        for wf_name, wf in self.workflows.items():
            for state in wf.states:
                if state != "SIGN_REQUESTED" and state not in wf.emitters:
                    raise ValueError(
                        f"Workflow {wf_name!r} pre-sign state {state!r} is missing an emitter"
                    )
            for state, emitter in wf.emitters.items():
                if state not in wf.states:
                    raise ValueError(
                        f"Workflow {wf_name!r} emitter state {state!r} is not in states {wf.states}"
                    )
                if emitter not in known_services:
                    raise ValueError(
                        f"Workflow {wf_name!r} emitter {emitter!r} for state {state!r} "
                        f"is not a known service"
                    )
        return self


def load_policy(path: str | Path = "guard/policies.yaml") -> Policy:
    """Load and validate *path* into a :class:`Policy`, raising :class:`PolicyError`."""
    policy_path = Path(path)
    if not policy_path.is_file():
        raise PolicyError(f"Policy file not found: {policy_path}")
    try:
        raw: Any = yaml.safe_load(policy_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise PolicyError(f"Failed to parse YAML policy {policy_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise PolicyError(f"Policy file {policy_path} must be a YAML mapping")
    try:
        return Policy.model_validate(raw)
    except ValidationError as exc:
        raise PolicyError(f"Invalid policy {policy_path}: {exc}") from exc
