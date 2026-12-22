"""Read-only helpers for the Flow Guard Arabic RTL dashboard. Owner: AI-1 (P2-J)."""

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


def fetch_decisions(limit: int = 50) -> list[dict[str, Any]]:
    url = os.getenv("GUARD_DECISIONS_URL", "http://guard:8000/decisions")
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


def fetch_recent_ledger(limit: int = 50) -> list[dict[str, Any]]:
    """Fallback read-only query against ``ledger`` when guard is offline (legacy mode)."""
    dsn = os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not dsn:
        return []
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
    except (OSError, psycopg.Error):
        return []
