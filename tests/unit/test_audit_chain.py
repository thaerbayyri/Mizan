"""Unit tests for the hash-chained audit log using in-memory rows. Owner: SEC-3."""

from __future__ import annotations

from guard.audit_log import GENESIS_HASH, compute_hash, verify_rows


def _build_chain(count: int = 10) -> list[dict]:
    rows: list[dict] = []
    prev = GENESIS_HASH
    for idx in range(1, count + 1):
        body = {
            "ts": f"2026-11-22T10:00:{idx:02d}.000Z",
            "payment_id": f"00000000-0000-4000-8000-{idx:012d}",
            "decision": "ALLOW",
            "reason_codes": [],
            "request": {"amount_jod": "100.000"},
            "prev_hash": prev,
        }
        row_hash = compute_hash(prev, body)
        rows.append({"id": idx, **body, "hash": row_hash})
        prev = row_hash
    return rows


def test_intact_chain_passes() -> None:
    rows = _build_chain(10)
    ok, msg = verify_rows(rows)
    assert ok is True
    assert msg.startswith("OK 10 rows, head=")


def test_modified_row_detected_at_exact_id() -> None:
    rows = _build_chain(10)
    rows[4]["decision"] = "BLOCK"
    ok, msg = verify_rows(rows)
    assert ok is False
    assert "BROKEN at id=5" in msg


def test_deleted_row_detected_as_gap() -> None:
    rows = _build_chain(10)
    del rows[3]  # removes id=4
    ok, msg = verify_rows(rows)
    assert ok is False
    assert "BROKEN at id=5" in msg


def test_reordered_rows_detected() -> None:
    rows = _build_chain(5)
    rows[1], rows[2] = rows[2], rows[1]
    ok, msg = verify_rows(rows)
    assert ok is False
    assert "BROKEN at id=3" in msg
