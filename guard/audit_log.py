"""Append-only SHA-256 hash-chained audit log. Owner: SEC-3.

See docs/SPEC.md §5.9 and P1-D.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from bank.common.canonical import canonical_json

GENESIS_HASH = "0" * 64
AUDIT_LOCK_ID = 42_000_001


def _normalize_ts(ts: datetime | str) -> str:
    if isinstance(ts, datetime):
        utc = ts.replace(tzinfo=UTC) if ts.tzinfo is None else ts.astimezone(UTC)
        millis = utc.microsecond // 1000
        return f"{utc.strftime('%Y-%m-%dT%H:%M:%S')}.{millis:03d}Z"
    return ts


def compute_hash(prev_hash: str, row_without_hash: dict[str, Any]) -> str:
    """Compute ``sha256(prev_hash + canonical_json(row_without_hash)).hexdigest()``."""
    payload = prev_hash.encode("ascii") + canonical_json(row_without_hash)
    return hashlib.sha256(payload).hexdigest()


def verify_rows(
    rows: list[dict[str, Any]],
    *,
    expected_min_id: int | None = None,
    expected_head: str | None = None,
) -> tuple[bool, str]:
    """Pure verifier for an ordered list of audit rows.

    Detects modified fields, broken links, deleted rows, reordered rows,
    and optional tail truncation via *expected_min_id* / *expected_head*.
    """
    prev_hash = GENESIS_HASH
    prev_id = 0
    for row in rows:
        row_id = int(row["id"])
        if row_id <= prev_id:
            return (
                False,
                f"BROKEN at id={row_id}: non-monotonic id (prev_id={prev_id})",
            )
        if str(row["prev_hash"]) != prev_hash:
            return (
                False,
                f"BROKEN at id={row_id}: expected prev_hash={prev_hash} got {row['prev_hash']}",
            )
        row_without_hash = {
            "ts": _normalize_ts(row["ts"]),
            "payment_id": str(row["payment_id"]) if row.get("payment_id") is not None else None,
            "decision": row["decision"],
            "reason_codes": row["reason_codes"],
            "request": row["request"],
            "prev_hash": str(row["prev_hash"]),
        }
        computed = compute_hash(prev_hash, row_without_hash)
        if str(row["hash"]) != computed:
            return False, f"BROKEN at id={row_id}: expected {computed} got {row['hash']}"
        prev_hash = computed
        prev_id = row_id

    if expected_min_id is not None and prev_id < expected_min_id:
        return (
            False,
            f"TRUNCATED: head id={prev_id} is below expected_min_id={expected_min_id}",
        )
    if expected_head is not None and prev_hash != expected_head:
        return (
            False,
            f"HEAD_MISMATCH: expected head={expected_head} got {prev_hash}",
        )
    return True, f"OK {len(rows)} rows, head={prev_hash}"


def head(conn: Any) -> tuple[int, str]:
    """Return ``(id, hash)`` of the latest audit log entry, or ``(0, GENESIS_HASH)``."""
    with conn.cursor() as cur:
        cur.execute("SELECT id, hash FROM audit_log ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
    if row is None:
        return 0, GENESIS_HASH
    if isinstance(row, dict):
        return int(row["id"]), str(row["hash"])
    return int(row[0]), str(row[1])


def append(
    conn: Any,
    decision: str,
    payment_id: str | None,
    reason_codes: list[str],
    request: dict[str, Any],
    *,
    ts: datetime | None = None,
    commit: bool = True,
) -> dict[str, Any]:
    """Append a hash-chained row to ``audit_log`` under an advisory transaction lock."""
    event_ts = (ts or datetime.now(UTC)).astimezone(UTC)
    ts_str = _normalize_ts(event_ts)

    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(%s)", (AUDIT_LOCK_ID,))
        cur.execute("SELECT hash FROM audit_log ORDER BY id DESC LIMIT 1")
        last = cur.fetchone()
        if last is None:
            prev_hash = GENESIS_HASH
        elif isinstance(last, dict):
            prev_hash = str(last["hash"])
        else:
            prev_hash = str(last[0])

        row_without_hash: dict[str, Any] = {
            "ts": ts_str,
            "payment_id": str(payment_id) if payment_id is not None else None,
            "decision": decision,
            "reason_codes": list(reason_codes),
            "request": request,
            "prev_hash": prev_hash,
        }
        row_hash = compute_hash(prev_hash, row_without_hash)

        cur.execute(
            """
            INSERT INTO audit_log
                (ts, payment_id, decision, reason_codes, request, prev_hash, hash)
            VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s, %s)
            RETURNING id
            """,
            (
                ts_str,
                row_without_hash["payment_id"],
                decision,
                json.dumps(row_without_hash["reason_codes"], ensure_ascii=False),
                json.dumps(request, ensure_ascii=False),
                prev_hash,
                row_hash,
            ),
        )
        inserted = cur.fetchone()
        row_id = int(inserted["id"] if isinstance(inserted, dict) else inserted[0])

    if commit:
        conn.commit()
    return {"id": row_id, **row_without_hash, "hash": row_hash}
