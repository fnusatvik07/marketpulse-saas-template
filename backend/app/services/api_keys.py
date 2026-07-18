"""API key data access — Level 5.

Security model (say this to the class):
  - We generate a random key like "mp_live_xxxxx" and show it to the user ONCE.
  - We store only its sha256 HASH + a short prefix. If the DB leaks, the keys are
    useless. Even we can't recover a lost key — the user must roll a new one.
"""
import hashlib
import secrets

from psycopg import Connection

_META = "id, name, key_prefix, last_used_at, revoked, created_at"


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def create_key(conn: Connection, tenant_id: str, name: str) -> dict:
    """Create a key. Returns metadata PLUS the raw key (shown only this once)."""
    raw = "mp_live_" + secrets.token_urlsafe(24)
    prefix = raw[:12]
    with conn.cursor() as cur:
        cur.execute(
            f"insert into public.api_keys (tenant_id, name, key_prefix, key_hash) "
            f"values (%s, %s, %s, %s) returning {_META}",
            (tenant_id, name, prefix, _hash(raw)),
        )
        row = cur.fetchone()
    row["key"] = raw  # returned once, never stored
    return row


def list_keys(conn: Connection, tenant_id: str) -> list[dict]:
    """List keys with each key's usage today (calls made with that key)."""
    with conn.cursor() as cur:
        cur.execute(
            f"""
            select {', '.join('k.' + c for c in _META.split(', '))},
                   coalesce(u.n, 0) as used_today
            from public.api_keys k
            left join (
                select api_key_id, count(*) n from public.usage_logs
                where tenant_id = %s and created_at >= date_trunc('day', now())
                group by api_key_id
            ) u on u.api_key_id = k.id
            where k.tenant_id = %s
            order by k.created_at desc
            """,
            (tenant_id, tenant_id),
        )
        return cur.fetchall()


def revoke_key(conn: Connection, tenant_id: str, key_id: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            "update public.api_keys set revoked = true "
            "where id = %s and tenant_id = %s returning id",
            (key_id, tenant_id),
        )
        return cur.fetchone() is not None


def verify_key(conn: Connection, raw: str) -> dict | None:
    """Return {tenant_id, key_id} for a valid, non-revoked key (stamps last_used_at)."""
    with conn.cursor() as cur:
        cur.execute(
            "update public.api_keys set last_used_at = now() "
            "where key_hash = %s and revoked = false returning tenant_id, id",
            (_hash(raw),),
        )
        row = cur.fetchone()
        if not row:
            return None
        return {"tenant_id": str(row["tenant_id"]), "key_id": str(row["id"])}
