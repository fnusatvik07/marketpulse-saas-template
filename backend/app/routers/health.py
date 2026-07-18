"""Health checks — no auth required."""
from fastapi import APIRouter, HTTPException

from .. import db

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {"status": "ok", "version": "v3 — backend + supabase"}


@router.get("/health/db")
def health_db():
    """Confirms the backend can reach Supabase Postgres."""
    try:
        with db.pool.connection() as conn, conn.cursor() as cur:
            cur.execute("select 1 as ok")
            cur.fetchone()
        return {"db": "ok"}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=f"db unreachable: {exc}")
