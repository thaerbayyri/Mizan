"""Read-only and operator helpers for the Flow Guard dashboards. Owner: AI-1 (P4-D)."""

from __future__ import annotations

import json
import os
import random
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import psycopg
from psycopg.rows import dict_row


def format_jod(value: str | float | Decimal) -> str:
    """Format a monetary amount as JOD with thousands separators."""
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, ArithmeticError):
        return "0.000 JOD"
    return f"{dec:,.3f} JOD"


def parse_amount_jod(raw: str) -> Decimal | None:
    """Parse a positive JOD amount string, returning None if invalid."""
    try:
        dec = Decimal(raw.strip())
    except (InvalidOperation, ValueError, ArithmeticError):
        return None
    if not dec.is_finite() or dec <= 0:
        return None
    return dec


def _guard_base_url() -> str:
    return os.getenv("GUARD_BASE_URL", "http://guard:8000").rstrip("/")


def _database_url() -> str | None:
    env_url = os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        return None
    user = os.getenv("POSTGRES_USER", "flowguard")
    db = os.getenv("POSTGRES_DB", "flowguard")
    host = os.getenv("POSTGRES_HOST", "postgres")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def load_json_artifact(path: Path) -> dict[str, Any]:
    """Read a JSON metrics artifact safely, returning {} if absent or invalid."""
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        return {}
    return {}


def load_guarded_summary(path: Path = Path("results/guarded.json")) -> dict[str, Any]:
    return load_json_artifact(path)


def load_baseline_summary(path: Path = Path("results/baseline.json")) -> dict[str, Any]:
    return load_json_artifact(path)


def fetch_signer_stats() -> dict[str, Any]:
    url = os.getenv("SIGNER_STATS_URL", "http://signer_gateway:8000/stats")
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    return data
    except (httpx.HTTPError, ValueError):
        pass
    return {"settled_count": 0, "total_settled_jod": "0.000", "loss_jod": "0.000"}


def fetch_decisions(limit: int = 100) -> list[dict[str, Any]]:
    url = os.getenv("GUARD_DECISIONS_URL", f"{_guard_base_url()}/decisions")
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(url, params={"limit": limit})
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data
    except (httpx.HTTPError, ValueError):
        return []
    return []


def fetch_breaker_state() -> dict[str, Any]:
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{_guard_base_url()}/breaker")
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    return data
    except (httpx.HTTPError, ValueError):
        return {}
    return {}


def reset_breaker(operator_id: str, scope: str = "global") -> tuple[bool, str]:
    """Call POST /breaker/reset with the exact contract expected by guard/api_review.py."""
    payload = {"operator_id": operator_id.strip(), "scope": scope or "global"}
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.post(f"{_guard_base_url()}/breaker/reset", json=payload)
            return resp.status_code == 200, resp.text
    except (httpx.HTTPError, ValueError) as exc:
        return False, str(exc)


def fetch_review_queue() -> list[dict[str, Any]]:
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{_guard_base_url()}/review")
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data
    except (httpx.HTTPError, ValueError):
        return []
    return []


def submit_review_action(
    review_id: int,
    action: str,
    reviewer_id: str,
    reviewer_role: str = "reviewer",
) -> tuple[bool, str]:
    """Call POST /review/{review_id} matching ReviewActionBody in guard/api_review.py."""
    payload = {
        "reviewer_id": reviewer_id.strip(),
        "reviewer_role": reviewer_role,
        "action": action,
    }
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.post(f"{_guard_base_url()}/review/{review_id}", json=payload)
            return resp.status_code == 200, resp.text
    except (httpx.HTTPError, ValueError) as exc:
        return False, str(exc)


def fetch_audit_summary() -> dict[str, Any]:
    dsn = _database_url()
    if not dsn:
        return {"count": 0, "head_hash": "—"}
    try:
        with psycopg.connect(dsn, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM audit_log")
            count, max_id = cur.fetchone() or (0, 0)
            head_hash = "—"
            if max_id:
                cur.execute("SELECT hash FROM audit_log WHERE id = %s", (max_id,))
                row = cur.fetchone()
                if row:
                    head_hash = str(row[0])
            return {"count": int(count), "head_hash": head_hash}
    except (psycopg.Error, OSError, ValueError, RuntimeError):
        return {"count": 0, "head_hash": "—"}


def verify_audit_chain() -> tuple[bool, str]:
    dsn = _database_url()
    if not dsn:
        return False, "Database credentials are not configured (set POSTGRES_PASSWORD)."
    try:
        from scripts.verify_audit import verify_database

        return verify_database(dsn)
    except (psycopg.Error, OSError, ImportError, ValueError, RuntimeError) as exc:
        return False, str(exc)


def fetch_recent_ledger(limit: int = 50) -> list[dict[str, Any]]:
    """Fallback read-only query against ``ledger`` when guard decisions are empty."""
    dsn = _database_url()
    if not dsn:
        return []
    try:
        with (
            psycopg.connect(dsn, autocommit=True, row_factory=dict_row) as conn,
            conn.cursor() as cur,
        ):
            cur.execute(
                """
                SELECT payment_id, debit_account, credit_beneficiary,
                       amount_jod, channel, signed_at, mode
                FROM ledger
                ORDER BY signed_at DESC
                LIMIT %s
                """,
                (limit,),
            )
            return list(cur.fetchall())
    except (psycopg.Error, OSError, ValueError, RuntimeError):
        return []


def _rogue_base_url() -> str:
    return os.getenv("ROGUE_URL", "http://rogue:8000").rstrip("/")


def fetch_rogue_health() -> dict[str, Any]:
    """Check whether the untrusted ``rogue`` attacker container is reachable."""
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{_rogue_base_url()}/health")
            if resp.status_code == 200:
                data = resp.json()
                return {"online": True, "detail": data.get("service", "rogue")}
    except (httpx.HTTPError, ValueError):
        return {"online": False, "detail": "unreachable"}
    return {"online": False, "detail": "unhealthy"}


def launch_rogue_attack(
    *,
    target: str = "guard",
    count: int = 1,
    channel: str = "swift",
    amount_jod: str = "75000.000",
    seed: int = 42,
    op_type: str = "outgoing_transfer",
    replay_payment_id: str | None = None,
) -> list[dict[str, Any]]:
    """Dispatch unauthorized signing attempts via the ``rogue`` container."""
    parsed_amt = parse_amount_jod(amount_jod)
    if parsed_amt is None:
        return [
            {
                "ts": datetime.now(UTC).strftime("%H:%M:%S.%f")[:-3],
                "payment_id": "invalid",
                "target": target,
                "channel": channel,
                "amount_jod": "0.000",
                "http_status": 0,
                "decision": "ERROR",
                "reason": "Invalid amount_jod: must be a positive decimal",
            }
        ]
    normalized_amt = f"{parsed_amt:.3f}"
    capped_count = max(1, min(int(count), 20))
    rng = random.Random(seed)
    results: list[dict[str, Any]] = []
    attack_url = f"{_rogue_base_url()}/attack"

    with httpx.Client(timeout=5.0) as client:
        for _ in range(capped_count):
            pid = replay_payment_id or str(uuid4())
            acct = f"acc-{rng.randint(1, 50):04d}"
            ben = f"ben-attacker-{rng.randint(1, 20):02d}"
            payload: dict[str, Any] = {
                "payment_id": pid,
                "op_type": op_type,
                "channel": channel,
                "amount_jod": normalized_amt,
                "service_id": "payments_svc",
                "account_id": acct,
                "beneficiary_id": ben,
            }
            ts = datetime.now(UTC).strftime("%H:%M:%S.%f")[:-3]
            try:
                resp = client.post(attack_url, json={"target": target, "payload": payload})
                if resp.status_code == 200:
                    data = resp.json()
                    up_status = int(data.get("upstream_status", 0))
                    body = data.get("response") or {}
                    if isinstance(body, dict) and body.get("decision"):
                        decision = str(body["decision"])
                        reasons = [
                            str(r)
                            for r in (body.get("reasons_en") or body.get("reason_codes") or [])
                        ]
                    elif up_status == 200:
                        decision = "SIGNED"
                        reasons = ["Accepted without approval chain"]
                    else:
                        decision = "REJECTED"
                        detail = body.get("detail") if isinstance(body, dict) else str(body)
                        reasons = [str(detail or f"HTTP {up_status}")]
                else:
                    up_status = resp.status_code
                    decision = "ERROR"
                    reasons = [resp.text[:120]]
            except (httpx.HTTPError, OSError, ValueError) as exc:
                up_status = 0
                decision = "ERROR"
                reasons = [str(exc)[:120]]

            results.append(
                {
                    "ts": ts,
                    "payment_id": pid,
                    "target": target,
                    "channel": channel,
                    "amount_jod": normalized_amt,
                    "http_status": up_status,
                    "decision": decision,
                    "reason": "; ".join(reasons) if reasons else "—",
                }
            )
    return results
