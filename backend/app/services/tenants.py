"""Tenant data access. All SQL lives in services, never in routers."""
from psycopg import Connection

_COLUMNS = "id, owner_id, name, plan, daily_quota, created_at"

# Plan → daily request quota. In production a payment webhook flips the plan;
# in class we flip it with a button. This map is the single source of truth.
PLAN_QUOTAS = {"free": 5, "pro": 1000}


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
    """Idempotent + race-safe: with the owner_id unique constraint, concurrent
    first-login requests all resolve to the SAME tenant instead of duplicating."""
    with conn.cursor() as cur:
        cur.execute(
            f"insert into public.tenants (owner_id, name) values (%s, %s) "
            f"on conflict (owner_id) do update set name = public.tenants.name "
            f"returning {_COLUMNS}",
            (owner_id, name),
        )
        return cur.fetchone()


def set_plan(conn: Connection, tenant_id: str, plan: str) -> dict:
    """Change a tenant's plan and its quota together (the demo 'upgrade')."""
    quota = PLAN_QUOTAS[plan]
    with conn.cursor() as cur:
        cur.execute(
            f"update public.tenants set plan = %s, daily_quota = %s "
            f"where id = %s returning {_COLUMNS}",
            (plan, quota, tenant_id),
        )
        return cur.fetchone()
