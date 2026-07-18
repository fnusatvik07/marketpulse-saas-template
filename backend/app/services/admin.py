"""Admin data access — cross-tenant views. Uses the service-role DB connection,
so it can read auth.users emails and every tenant's data."""
from psycopg import Connection


def list_tenants(conn: Connection) -> list[dict]:
    """Every tenant with owner email, plan, quota, today's usage, and key count."""
    with conn.cursor() as cur:
        cur.execute(
            """
            select t.id, t.name, t.plan, t.daily_quota, t.created_at,
                   u.email as owner_email,
                   public.usage_today(t.id) as used_today,
                   (select count(*) from public.api_keys k
                    where k.tenant_id = t.id and not k.revoked) as active_keys
            from public.tenants t
            join auth.users u on u.id = t.owner_id
            order by t.created_at desc
            """
        )
        return cur.fetchall()


def stats(conn: Connection) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            """
            select
              (select count(*) from public.tenants) as tenants,
              (select count(*) from public.tenants where plan <> 'free') as paid,
              (select count(*) from public.api_keys where not revoked) as active_keys,
              (select count(*) from public.usage_logs
                 where created_at >= date_trunc('day', now())) as calls_today,
              (select count(*) from public.usage_logs) as calls_total
            """
        )
        return cur.fetchone()
