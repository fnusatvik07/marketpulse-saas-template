"""Usage metering — Level 7. One row per API call powers rate limiting + the
usage dashboard."""
from psycopg import Connection


def usage_today(conn: Connection, tenant_id: str) -> int:
    """Calls this tenant has made since midnight UTC (via the SQL helper)."""
    with conn.cursor() as cur:
        cur.execute("select public.usage_today(%s) as n", (tenant_id,))
        return cur.fetchone()["n"]


def log_usage(
    conn: Connection,
    tenant_id: str,
    endpoint: str,
    status_code: int,
    api_key_id: str | None = None,
) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "insert into public.usage_logs (tenant_id, api_key_id, endpoint, status_code) "
            "values (%s, %s, %s, %s)",
            (tenant_id, api_key_id, endpoint, status_code),
        )
