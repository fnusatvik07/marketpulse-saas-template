"""API key management — dashboard routes, require a logged-in user (JWT)."""
from fastapi import APIRouter, Depends, HTTPException

from .. import db
from ..models import ApiKeyCreate, ApiKeyCreated, ApiKeyOut
from ..security import get_current_tenant
from ..services import api_keys as apikey_svc

router = APIRouter(prefix="/api-keys", tags=["api-keys"])


@router.get("", response_model=list[ApiKeyOut])
def list_keys(tenant: dict = Depends(get_current_tenant)):
    with db.pool.connection() as conn:
        return apikey_svc.list_keys(conn, tenant["id"])


@router.post("", response_model=ApiKeyCreated, status_code=201)
def create_key(body: ApiKeyCreate, tenant: dict = Depends(get_current_tenant)):
    """Create a key. The raw key is in the response ONCE — never shown again."""
    with db.pool.connection() as conn:
        return apikey_svc.create_key(conn, tenant["id"], body.name)


@router.delete("/{key_id}", status_code=204)
def revoke_key(key_id: str, tenant: dict = Depends(get_current_tenant)):
    with db.pool.connection() as conn:
        if not apikey_svc.revoke_key(conn, tenant["id"], key_id):
            raise HTTPException(status_code=404, detail="Key not found")
