"""A small connection pool to Supabase Postgres.

The backend connects with the DATABASE password (full privileges) — it is a
trusted server. Row-Level Security matters for the *anon*/public key path; our
server-side code enforces tenancy in SQL (WHERE owner_id = ...).
"""
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from .config import settings

pool: ConnectionPool | None = None


def init_pool() -> ConnectionPool:
    """Open the pool once at startup."""
    global pool
    if pool is None:
        pool = ConnectionPool(
            settings.postgres_uri,
            min_size=1,
            max_size=5,
            kwargs={"autocommit": True, "row_factory": dict_row},
            open=True,
        )
    return pool


def close_pool() -> None:
    global pool
    if pool is not None:
        pool.close()
        pool = None
