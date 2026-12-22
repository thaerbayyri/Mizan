"""Read-only and operator helpers for the Flow Guard English LTR dashboard. Owner: AI-1 (P4-D)."""

from __future__ import annotations

import os
from decimal import Decimal
from typing import Any

import httpx


def format_jod(value: str | float | Decimal) -> str:
    """Format a monetary amount as JOD with thousands separators."""
    try:
        dec = Decimal(str(value))
    except (ValueError, ArithmeticError):
        return "0.000 JOD"
    return f"{dec:,.3f} JOD"


def _guard_base_url() -> str:
    return os.getenv("GUARD_BASE_URL", "http://guard:8000").rstrip("/")


def _database_url() -> str:
    env_url = os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    user = os.getenv("POSTGRES_USER", "flowguard")
    password = os.getenv("POSTGRES_PASSWORD", "change-me-local-only")
    db = os.getenv("POSTGRES_DB", "flowguard")
    host = os.getenv("POSTGRES_HOST", "postgres")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def fetch_signer_stats() -> dict[str, Any]:
    url = os.getenv("SIGNER_STATS_URL", "http://signer_gateway:8000/stats")
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                return resp.json()
    except (httpx.HTTPError, ValueError):
        return {"settled_count": 0, "total_settled_jod": "0.000", "loss_jod": "0.000"}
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
                return resp.json()
    except (httpx.HTTPError, ValueError):
        return {}
    return {}


def reset_breaker(operator_id: str, channel: str | None = None) -> tuple[bool, str]:
    payload: dict[str, Any] = {"operator_id": operator_id}
    if channel:
        payload["channel"] = channel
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


def submit_review_action(review_id: int, action: str, reviewer_id: str) -> tuple[bool, str]:
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.post(
                f"{_guard_base_url()}/review/{review_id}/{action}",
                json={"reviewer_id": reviewer_id},
            )
            return resp.status_code == 200, resp.text
    except (httpx.HTTPError, ValueError) as exc:
        return False, str(exc)


def fetch_audit_summary() -> dict[str, Any]:
    dsn = _database_url()
    try:
        import psycopg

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
    except (OSError, ImportError, ValueError, RuntimeError):
        return {"count": 0, "head_hash": "—"}


def verify_audit_chain() -> tuple[bool, str]:
    dsn = _database_url()
    try:
        from scripts.verify_audit import verify_database

        ok, message = verify_database(dsn)
        return ok, message
    except (OSError, ImportError, ValueError, RuntimeError) as exc:
        return False, str(exc)


def fetch_recent_ledger(limit: int = 50) -> list[dict[str, Any]]:
    """Fallback read-only query against ``ledger`` when guard is offline (legacy mode)."""
    dsn = _database_url()
    try:
        import psycopg
        from psycopg.rows import dict_row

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
    except (OSError, ImportError, ValueError, RuntimeError):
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
) -> list[dict[str, Any]]:
    """Dispatch unauthorized signing attempts via the ``rogue`` container."""
    import random
    from datetime import UTC, datetime
    from uuid import uuid4

    rng = random.Random(seed)
    results: list[dict[str, Any]] = []
    attack_url = f"{_rogue_base_url()}/attack"

    with httpx.Client(timeout=6.0) as client:
        for _ in range(max(1, count)):
            pid = str(uuid4())
            acct = f"acc-{rng.randint(1, 50):04d}"
            ben = f"ben-attacker-{rng.randint(1, 20):02d}"
            payload: dict[str, Any] = {
                "payment_id": pid,
                "op_type": op_type,
                "channel": channel,
                "amount_jod": amount_jod,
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
                    "amount_jod": amount_jod,
                    "http_status": up_status,
                    "decision": decision,
                    "reason": "; ".join(reasons) if reasons else "—",
                }
            )
    return results
