"""Authentication — Level 4.

Two ideas:
  1. Humans authenticate with a Supabase JWT (issued when they log in on the
     frontend). We VERIFY that JWT here.
  2. Every user maps to exactly one tenant, auto-created on first login.

Supabase signs user access tokens with asymmetric keys (ES256/RS256). We verify
them against the project's public JWKS endpoint. (API-key auth for machines
arrives in Level 5.)
"""
from functools import lru_cache

import jwt
from fastapi import Depends, Header, HTTPException, Request

from . import db
from .config import settings
from .services import api_keys as apikey_svc
from .services import tenants as tenant_svc
from .services import usage as usage_svc


@lru_cache(maxsize=1)
def _jwk_client() -> jwt.PyJWKClient:
    """Cached client that fetches Supabase's public signing keys (JWKS)."""
    url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
    return jwt.PyJWKClient(url, headers={"apikey": settings.supabase_anon_key})


def verify_jwt(token: str) -> dict:
    """Validate a Supabase access token and return its claims."""
    try:
        signing_key = _jwk_client().get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}")


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    """FastAPI dependency: require a valid `Authorization: Bearer <jwt>`."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    claims = verify_jwt(authorization.split(" ", 1)[1])
    return {"id": claims["sub"], "email": claims.get("email")}


def get_current_tenant(user: dict = Depends(get_current_user)) -> dict:
    """Resolve the caller's tenant, creating one on first login."""
    with db.pool.connection() as conn:
        tenant = tenant_svc.get_by_owner(conn, user["id"])
        if tenant is None:
            name = (user.get("email") or "New user").split("@")[0] + "'s workspace"
            tenant = tenant_svc.create(conn, owner_id=user["id"], name=name)
        return tenant


# --- Auth plane #2: machines authenticate with an API key -------------------
def require_api_key(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None),
) -> str:
    """FastAPI dependency for the public API. Accepts the key via the
    `X-API-Key` header or `Authorization: Bearer mp_live_...`. Returns the
    tenant_id that owns the key, or 401."""
    raw = x_api_key
    if not raw and authorization and authorization.lower().startswith("bearer "):
        raw = authorization.split(" ", 1)[1]
    if not raw:
        raise HTTPException(status_code=401, detail="Missing API key")
    with db.pool.connection() as conn:
        tenant_id = apikey_svc.verify_key(conn, raw)
    if tenant_id is None:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key")
    return tenant_id


def enforce_rate_limit(request: Request, tenant_id: str = Depends(require_api_key)) -> str:
    """Meter every call and block once the tenant's daily quota is spent.
    Runs after require_api_key on the public API. This is what protects our
    upstream (Oxylabs/OpenAI) spend."""
    with db.pool.connection() as conn:
        used = usage_svc.usage_today(conn, tenant_id)
        tenant = tenant_svc.get_by_id(conn, tenant_id)
        quota = tenant["daily_quota"]
        allowed = used < quota
        # Log the attempt either way (success AND the blocked 429).
        usage_svc.log_usage(conn, tenant_id, request.url.path, 200 if allowed else 429)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail=f"Daily limit reached ({quota}/day on the {tenant['plan']} plan). "
            f"Upgrade your plan to continue.",
        )
    return tenant_id
