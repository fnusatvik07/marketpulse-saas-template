"""Tenant data access. All SQL lives in services, never in routers."""
from psycopg import Connection

_COLUMNS = "id, owner_id, name, plan, daily_quota, created_at"


def get_by_owner(conn: Connection, owner_id: str) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(
            f"select {_COLUMNS} from public.tenants where owner_id = %s",
            (owner_id,),
        )
        return cur.fetchone()


def get_by_id(conn: Connection, tenant_id: str) -> dict | None:
    with conn.cursor() as cur:
        cur.execute(
            f"select {_COLUMNS} from public.tenants where id = %s",
            (tenant_id,),
        )
        return cur.fetchone()


def create(conn: Connection, owner_id: str, name: str) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            f"insert into public.tenants (owner_id, name) values (%s, %s) "
            f"returning {_COLUMNS}",
            (owner_id, name),
        )
        return cur.fetchone()
