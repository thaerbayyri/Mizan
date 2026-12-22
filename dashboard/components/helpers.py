"""Read-only and operator helpers for the Flow Guard Arabic RTL dashboard. Owner: AI-1 (P4-D)."""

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
        return "0.000 د.أ"
    return f"{dec:,.3f} د.أ"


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
