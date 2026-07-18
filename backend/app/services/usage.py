"""Usage metering — Level 7. One row per API call powers rate limiting + the
usage dashboard."""
from psycopg import Connection


def usage_today(conn: Connection, tenant_id: str) -> int:
    """Calls this tenant has made since midnight UTC (via the SQL helper)."""
    with conn.cursor() as cur:
        cur.execute("select public.usage_today(%s) as n", (tenant_id,))
        return cur.fetchone()["n"]


def usage_series(conn: Connection, tenant_id: str, days: int = 14) -> list[dict]:
    """Per-day call counts for the last `days` days (for the dashboard chart)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            select to_char(d::date, 'YYYY-MM-DD') as day, coalesce(c.n, 0) as count
            from generate_series(current_date - (%s - 1) * interval '1 day',
                                 current_date, interval '1 day') d
            left join (
                select created_at::date as day, count(*) n
                from public.usage_logs
                where tenant_id = %s
                group by 1
            ) c on c.day = d::date
            order by d
            """,
            (days, tenant_id),
        )
        return cur.fetchall()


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
