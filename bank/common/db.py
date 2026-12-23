"""PostgreSQL connection helper for bank services. Owner: SEC-4."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.rows import dict_row

try:
    from psycopg_pool import ConnectionPool
except ImportError:  # pragma: no cover - optional fallback if pool pkg not installed
    ConnectionPool = None  # type: ignore[assignment,misc]


def create_db_pool(
    database_url: str,
    *,
    min_size: int = 2,
    max_size: int = 10,
    timeout: float = 5.0,
) -> Any:
    """Create a bounded psycopg3 connection pool with dict rows."""
    if not database_url:
        raise RuntimeError("DATABASE_URL or POSTGRES_PASSWORD must be configured")
    if ConnectionPool is None:
        return None
    return ConnectionPool(
        conninfo=database_url,
        min_size=min_size,
        max_size=max_size,
        timeout=timeout,
        kwargs={"row_factory": dict_row, "connect_timeout": 3},
        open=True,
    )


@contextmanager
def db_conn(
    database_url: str,
    *,
    autocommit: bool = False,
    pool: Any = None,
) -> Iterator[psycopg.Connection]:
    """Yield a psycopg3 connection configured with dict rows."""
    if pool is not None:
        with pool.connection() as conn:
            prev_autocommit = conn.autocommit
            if prev_autocommit != autocommit:
                conn.autocommit = autocommit
            try:
                yield conn
            finally:
                if not autocommit and conn.info.transaction_status != 0:
                    conn.rollback()
                if conn.autocommit != prev_autocommit:
                    conn.autocommit = prev_autocommit
        return

    if not database_url:
        raise RuntimeError("DATABASE_URL or POSTGRES_PASSWORD must be configured")
    conn = psycopg.connect(
        database_url,
        autocommit=autocommit,
        row_factory=dict_row,
        connect_timeout=3,
    )
    try:
        yield conn
    finally:
        conn.close()


def ping_db(database_url: str, *, pool: Any = None) -> bool:
    """Return True if PostgreSQL answers ``SELECT 1``."""
    try:
        with db_conn(database_url, autocommit=True, pool=pool) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return True
    except (psycopg.Error, OSError, RuntimeError):
        return False
