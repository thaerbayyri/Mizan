"""Static emitter check verifying services only emit policy-allowed event types. Owner: SEC-2."""

from __future__ import annotations

import ast
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = REPO_ROOT / "guard" / "policies.yaml"

SERVICE_FILES: dict[str, Path] = {
    "payments_svc": REPO_ROOT / "bank" / "payments_svc.py",
    "approvals_svc": REPO_ROOT / "bank" / "approvals_svc.py",
    "limits_svc": REPO_ROOT / "bank" / "limits_svc.py",
    "payroll_svc": REPO_ROOT / "bank" / "payroll_svc.py",
    "signer_gateway": REPO_ROOT / "bank" / "signer_gateway.py",
}


def _extract_emitted_event_types(path: Path) -> set[str]:
    """Walk AST of a service module and collect string literals passed as event_type=."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    emitted: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            for kw in node.keywords:
                if (
                    kw.arg == "event_type"
                    and isinstance(kw.value, ast.Constant)
                    and isinstance(kw.value.value, str)
                ):
                    emitted.add(kw.value.value)
    return emitted


def _allowed_emitters_from_policy() -> dict[str, set[str]]:
    policy = yaml.safe_load(POLICY_PATH.read_text(encoding="utf-8"))
    allowed: dict[str, set[str]] = {
        "signer_gateway": {"SIGNED", "SETTLED"},
        "guard": {"SIGN_REQUESTED"},
    }
    for workflow in policy["workflows"].values():
        for event_type, service_id in workflow["emitters"].items():
            allowed.setdefault(service_id, set()).add(event_type)
    return allowed


def test_every_service_emits_only_allowed_event_types() -> None:
    allowed = _allowed_emitters_from_policy()
    for service_id, path in SERVICE_FILES.items():
        emitted = _extract_emitted_event_types(path)
        assert emitted, f"Expected {service_id} ({path}) to emit at least one event"
        unauthorized = emitted - allowed.get(service_id, set())
        assert not unauthorized, (
            f"{service_id} emits unauthorized event types: {sorted(unauthorized)}"
        )
