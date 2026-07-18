"""Public developer API — authenticated with an API KEY, not a login.

This is what customers call from their own backend. The real extraction endpoint
(the agent) arrives in Level 9; for now /v1/whoami proves key-auth works.
"""
from fastapi import APIRouter, Depends

from .. import db
from ..security import enforce_rate_limit
from ..services import tenants as tenant_svc

router = APIRouter(prefix="/v1", tags=["public-api"])


@router.get("/whoami")
def whoami(tenant_id: str = Depends(enforce_rate_limit)):
    """Return which tenant this API key belongs to."""
    with db.pool.connection() as conn:
        tenant = tenant_svc.get_by_id(conn, tenant_id)
    return {
        "authenticated_via": "api_key",
        "tenant_id": tenant_id,
        "tenant": tenant["name"] if tenant else None,
        "plan": tenant["plan"] if tenant else None,
    }
