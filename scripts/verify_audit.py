"""CLI verifier for the PostgreSQL hash-chained audit_log. Owner: SEC-3.

Exits 0 on intact chain, 1 on any tamper/deletion/reordering.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from guard.audit_log import verify_rows


def _default_db_url() -> str:
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    user = os.getenv("POSTGRES_USER", "flowguard")
    password = os.getenv("POSTGRES_PASSWORD", "change-me-local-only")
    db = os.getenv("POSTGRES_DB", "flowguard")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def verify_database(database_url: str) -> tuple[bool, str]:
    with (
        psycopg.connect(database_url, autocommit=True, row_factory=dict_row) as conn,
        conn.cursor() as cur,
    ):
        cur.execute(
            """
            SELECT id, ts, payment_id, decision, reason_codes, request, prev_hash, hash
            FROM audit_log
            ORDER BY id ASC
            """
        )
        rows = list(cur.fetchall())
    return verify_rows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify Flow Guard audit_log hash chain.")
    parser.add_argument("--database-url", default=_default_db_url())
    args = parser.parse_args()

    ok, message = verify_database(args.database_url)
    print(message)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
