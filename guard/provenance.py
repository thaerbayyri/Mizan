"""Caller provenance verifier (mTLS CN + pinned image ID + allowed op). Owner: SEC-1.

See docs/SPEC.md §5.3 and P2-C.
Pure logic with injected attestor so every branch is unit-testable without Docker.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from guard.policies import Policy
from guard.state_machine import Result


class Attestor(Protocol):
    def image_for_ip(self, ip: str) -> str | None: ...


def load_image_lock(path: str | Path = "guard/trusted_images.lock.json") -> dict[str, list[str]]:
    """Load the pinned ``{service_id: [image_id, ...]}`` lock file."""
    lock_path = Path(path)
    if not lock_path.is_file():
        return {}
    raw = json.loads(lock_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return {}
    return {str(k): [str(item) for item in v] for k, v in raw.items() if isinstance(v, list)}


def _image_check_disabled() -> bool:
    if os.getenv("PROVENANCE_IMAGE_CHECK", "on").lower() != "off":
        return False
    env = os.getenv("ENV", "production").lower()
    if env != "test":
        raise RuntimeError(
            f"PROVENANCE_IMAGE_CHECK=off is forbidden unless ENV=test (got ENV={env!r})"
        )
    return True


def trusted(
    cn: str | None,
    ip: str | None,
    op_type: str,
    policy: Policy,
    lock: Mapping[str, list[str]],
    attestor: Attestor | None,
    *,
    channel: str | None = None,
    skip_image_check: bool | None = None,
) -> Result:
    """Verify caller identity, container image digest, allowed operation type, and channel.

    Returns ``Result(ok=True)`` only when all checks pass.
    """
    reasons: list[str] = []

    if not cn or cn not in policy.services:
        return Result(ok=False, reasons=["UNTRUSTED_SOURCE"])

    svc_policy = policy.services[cn]
    disable_image = _image_check_disabled() if skip_image_check is None else skip_image_check

    if not disable_image:
        allowed_images = set(lock.get(cn, []))
        if not allowed_images or not ip or attestor is None:
            reasons.append("UNTRUSTED_SOURCE")
        else:
            observed_image = attestor.image_for_ip(ip)
            if observed_image is None or observed_image not in allowed_images:
                reasons.append("UNTRUSTED_SOURCE")

    if op_type not in svc_policy.allowed_ops:
        reasons.append("OP_NOT_ALLOWED")

    if (
        channel is not None
        and svc_policy.channels
        and channel not in svc_policy.channels
        and "OP_NOT_ALLOWED" not in reasons
    ):
        reasons.append("OP_NOT_ALLOWED")

    return Result(ok=len(reasons) == 0, reasons=reasons)
