"""Admin routes — cross-tenant control. Every route requires an admin (email in
ADMIN_EMAILS). This is the 'operator' view: see all customers, upgrade anyone."""
from fastapi import APIRouter, Depends, HTTPException

from .. import db
from ..models import AdminTenant, PlanUpdate
from ..security import get_current_admin
from ..services import admin as admin_svc
from ..services import tenants as tenant_svc

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(get_current_admin)])


@router.get("/stats")
def stats():
    with db.pool.connection() as conn:
        return admin_svc.stats(conn)


@router.get("/tenants", response_model=list[AdminTenant])
def tenants():
    with db.pool.connection() as conn:
        return admin_svc.list_tenants(conn)


@router.post("/tenants/{tenant_id}/plan", response_model=AdminTenant)
def set_tenant_plan(tenant_id: str, body: PlanUpdate):
    """Upgrade/downgrade ANY tenant (admin power)."""
    if body.plan not in tenant_svc.PLAN_QUOTAS:
        raise HTTPException(status_code=400, detail=f"Unknown plan '{body.plan}'")
    with db.pool.connection() as conn:
        updated = tenant_svc.set_plan(conn, tenant_id, body.plan)
        if not updated:
            raise HTTPException(status_code=404, detail="Tenant not found")
        # Return the enriched admin row.
        for t in admin_svc.list_tenants(conn):
            if str(t["id"]) == str(tenant_id):
                return t
    raise HTTPException(status_code=404, detail="Tenant not found")
