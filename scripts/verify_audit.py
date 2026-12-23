"""CLI verifier for the PostgreSQL hash-chained audit_log. Owner: SEC-3.

Exits 0 on intact chain, 1 on any tamper/deletion/reordering/truncation.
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


def _load_dotenv_values() -> dict[str, str]:
    env_path = REPO_ROOT / ".env"
    if not env_path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def _default_db_url() -> str:
    env_url = os.getenv("DATABASE_URL")
    if env_url:
        return env_url
    dotenv = _load_dotenv_values()
    password = os.getenv("POSTGRES_PASSWORD") or dotenv.get("POSTGRES_PASSWORD")
    if not password:
        return ""
    user = os.getenv("POSTGRES_USER") or dotenv.get("POSTGRES_USER", "flowguard")
    db = os.getenv("POSTGRES_DB") or dotenv.get("POSTGRES_DB", "flowguard")
    host = os.getenv("POSTGRES_HOST") or dotenv.get("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT") or dotenv.get("POSTGRES_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"


def verify_database(
    database_url: str,
    *,
    expected_min_id: int | None = None,
    expected_head: str | None = None,
) -> tuple[bool, str]:
    if not database_url:
        raise RuntimeError("DATABASE_URL or POSTGRES_PASSWORD must be configured")
    with (
        psycopg.connect(
            database_url,
            autocommit=True,
            row_factory=dict_row,
            connect_timeout=3,
            options="-c statement_timeout=3000",
        ) as conn,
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
    return verify_rows(rows, expected_min_id=expected_min_id, expected_head=expected_head)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify Flow Guard audit_log hash chain.")
    parser.add_argument("--database-url", default=_default_db_url())
    parser.add_argument("--expected-min-id", type=int, default=None)
    parser.add_argument("--expected-head", default=None)
    args = parser.parse_args()

    if not args.database_url:
        print("ERROR: DATABASE_URL or POSTGRES_PASSWORD must be set", file=sys.stderr)
        sys.exit(1)

    ok, message = verify_database(
        args.database_url,
        expected_min_id=args.expected_min_id,
        expected_head=args.expected_head,
    )
    print(message)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
