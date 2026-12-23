"""Read-only and operator helpers for the Flow Guard dashboards. Owner: AI-1 (P4-D)."""

from __future__ import annotations

import json
import os
import ssl
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import httpx
import psycopg
from psycopg.rows import dict_row

try:
    _AMMAN_TZ: ZoneInfo | timezone = ZoneInfo("Asia/Amman")
except ZoneInfoNotFoundError:  # pragma: no cover
    _AMMAN_TZ = timezone(timedelta(hours=3))

MIN_JOD = Decimal("0.001")


def format_jod(value: str | float | Decimal) -> str:
    """Format a finite monetary amount as JOD with thousands separators."""
    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, ArithmeticError):
        return "0.000 JOD"
    if not dec.is_finite():
        return "0.000 JOD"
    return f"{dec:,.3f} JOD"


def parse_amount_jod(raw: str) -> Decimal | None:
    """Parse a positive JOD amount string (>= 0.001 JOD), returning None if invalid."""
    try:
        dec = Decimal(raw.strip())
    except (InvalidOperation, ValueError, ArithmeticError):
        return None
    if not dec.is_finite() or dec < MIN_JOD:
        return None
    return dec


def sanitize_url(url: str, fallback: str = "#") -> str:
    """Allow only http/https URLs to prevent javascript:/data: XSS injection."""
    parsed = urlparse(url.strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return url.strip()
    return fallback


def format_amman_ts(raw_ts: Any) -> str:
    """Format an ISO timestamp or datetime into Asia/Amman local time."""
    if not raw_ts:
        return "—"
    try:
        dt = raw_ts if isinstance(raw_ts, datetime) else datetime.fromisoformat(str(raw_ts))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return dt.astimezone(_AMMAN_TZ).strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return str(raw_ts)


def _guard_base_url() -> str:
    return (
        os.getenv("GUARD_API_URL") or os.getenv("GUARD_BASE_URL") or "https://guard_nginx:8443"
    ).rstrip("/")


def _admin_headers() -> dict[str, str]:
    token = os.getenv("GUARD_ADMIN_TOKEN", "")
    return {"X-Admin-Token": token} if token else {}


def _mtls_client(*, timeout: float = 3.0) -> httpx.Client:
    ca = Path(os.getenv("CA_CERT_PATH", "/run/secrets/ca.crt"))
    crt = Path(os.getenv("DASHBOARD_CERT_PATH", "/run/secrets/dashboard.crt"))
    key = Path(os.getenv("DASHBOARD_KEY_PATH", "/run/secrets/dashboard.key"))
    if ca.is_file() and crt.is_file() and key.is_file():
        ctx = ssl.create_default_context(cafile=str(ca))
        ctx.load_cert_chain(certfile=str(crt), keyfile=str(key))
        return httpx.Client(verify=ctx, timeout=timeout, headers=_admin_headers())
    return httpx.Client(timeout=timeout, headers=_admin_headers())


def _extract_error_detail(resp: httpx.Response) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict) and "detail" in body:
            return str(body["detail"])
    except ValueError:
        pass
    return f"HTTP {resp.status_code}"


def _database_url() -> str | None:
    env_url = os.getenv("DASHBOARD_DATABASE_URL") or os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        return None
    user = os.getenv("POSTGRES_USER", "dashboard_ro")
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


def load_bench_summary(path: Path = Path("results/bench.json")) -> dict[str, Any]:
    return load_json_artifact(path)


def fetch_signer_stats() -> tuple[dict[str, Any] | None, str | None]:
    url = os.getenv("SIGNER_STATS_URL", "https://signer_nginx:8443/stats")
    try:
        with _mtls_client(timeout=2.5) as client:
            resp = client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    return data, None
            return None, f"Signer stats unavailable ({_extract_error_detail(resp)})"
    except (httpx.HTTPError, ValueError, OSError) as exc:
        return None, f"Signer stats unreachable: {exc}"


def fetch_decisions(limit: int = 100) -> tuple[list[dict[str, Any]], str | None]:
    url = os.getenv("GUARD_DECISIONS_URL", f"{_guard_base_url()}/decisions")
    try:
        with _mtls_client(timeout=2.5) as client:
            resp = client.get(url, params={"limit": limit})
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data, None
            return [], f"Guard decisions unavailable ({_extract_error_detail(resp)})"
    except (httpx.HTTPError, ValueError, OSError) as exc:
        return [], f"Guard decisions unreachable: {exc}"


def fetch_breaker_state() -> tuple[dict[str, Any] | None, str | None]:
    try:
        with _mtls_client(timeout=2.5) as client:
            resp = client.get(f"{_guard_base_url()}/breaker")
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    return data, None
            return None, f"Circuit breaker unavailable ({_extract_error_detail(resp)})"
    except (httpx.HTTPError, ValueError, OSError) as exc:
        return None, f"Circuit breaker unreachable: {exc}"


def reset_breaker(operator_id: str, scope: str = "global") -> tuple[bool, str]:
    """Call POST /breaker/reset with the exact contract expected by guard/api_review.py."""
    payload = {"operator_id": operator_id.strip(), "scope": scope or "global"}
    try:
        with _mtls_client(timeout=3.0) as client:
            resp = client.post(f"{_guard_base_url()}/breaker/reset", json=payload)
            if resp.status_code == 200:
                data = resp.json()
                return (
                    True,
                    f"Status: {data.get('status', 'ok')} (scope: {data.get('scope', scope)})",
                )
            return False, _extract_error_detail(resp)
    except (httpx.HTTPError, ValueError, OSError) as exc:
        return False, str(exc)


def fetch_review_queue() -> tuple[list[dict[str, Any]], str | None]:
    try:
        with _mtls_client(timeout=2.5) as client:
            resp = client.get(f"{_guard_base_url()}/review")
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list):
                    return data, None
            return [], f"Review queue unavailable ({_extract_error_detail(resp)})"
    except (httpx.HTTPError, ValueError, OSError) as exc:
        return [], f"Review queue unreachable: {exc}"


def submit_review_action(
    review_id: int,
    action: str,
    reviewer_id: str,
) -> tuple[bool, str]:
    """Call POST /review/{review_id} matching ReviewActionBody in guard/api_review.py."""
    payload = {
        "reviewer_id": reviewer_id.strip(),
        "action": action,
    }
    try:
        with _mtls_client(timeout=3.0) as client:
            resp = client.post(f"{_guard_base_url()}/review/{review_id}", json=payload)
            if resp.status_code == 200:
                data = resp.json()
                status = str(data.get("status", "updated"))
                approvals = data.get("approvals")
                required = data.get("required_approvals")
                if status == "pending" and approvals is not None and required is not None:
                    return True, f"Approval recorded ({approvals}/{required} reviewers)"
                return True, f"Review item {status}"
            return False, _extract_error_detail(resp)
    except (httpx.HTTPError, ValueError, OSError) as exc:
        return False, str(exc)


def fetch_audit_summary() -> tuple[dict[str, Any] | None, str | None]:
    dsn = _database_url()
    if not dsn:
        return None, "Database credentials not configured"
    try:
        with (
            psycopg.connect(
                dsn,
                autocommit=True,
                connect_timeout=3,
                options="-c statement_timeout=3000",
            ) as conn,
            conn.cursor() as cur,
        ):
            cur.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM audit_log")
            count, max_id = cur.fetchone() or (0, 0)
            head_hash = "—"
            if max_id:
                cur.execute("SELECT hash FROM audit_log WHERE id = %s", (max_id,))
                row = cur.fetchone()
                if row:
                    head_hash = str(row[0])
            return {"count": int(count), "head_hash": head_hash}, None
    except (psycopg.Error, OSError, ValueError, RuntimeError) as exc:
        return None, f"Audit database unreachable: {exc}"


def verify_audit_chain() -> tuple[bool, str]:
    dsn = _database_url()
    if not dsn:
        return False, "Database credentials are not configured."
    try:
        from scripts.verify_audit import verify_database

        return verify_database(dsn)
    except (psycopg.Error, OSError, ImportError, ValueError, RuntimeError) as exc:
        return False, str(exc)


def fetch_recent_ledger(limit: int = 50) -> tuple[list[dict[str, Any]], str | None]:
    """Fallback read-only query against settled ledger when guard decisions are empty."""
    dsn = _database_url()
    if not dsn:
        return [], "Database credentials not configured"
    try:
        with (
            psycopg.connect(
                dsn,
                autocommit=True,
                row_factory=dict_row,
                connect_timeout=3,
                options="-c statement_timeout=3000",
            ) as conn,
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
            return list(cur.fetchall()), None
    except (psycopg.Error, OSError, ValueError, RuntimeError) as exc:
        return [], f"Ledger query failed: {exc}"


# Re-export rogue helpers for backward compatibility with existing imports.
from dashboard.components.rogue_client import fetch_rogue_health, launch_rogue_attack  # noqa: F401
