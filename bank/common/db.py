"""PostgreSQL connection helper for bank services. Owner: SEC-4."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


@contextmanager
def db_conn(database_url: str, *, autocommit: bool = False) -> Iterator[psycopg.Connection]:
    """Yield a psycopg3 connection configured with dict rows."""
    conn = psycopg.connect(database_url, autocommit=autocommit, row_factory=dict_row)
    try:
        yield conn
    finally:
        conn.close()


def ping_db(database_url: str) -> bool:
    """Return True if PostgreSQL answers ``SELECT 1``."""
    try:
        with db_conn(database_url, autocommit=True) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
        return True
    except (psycopg.Error, OSError):
        return False
