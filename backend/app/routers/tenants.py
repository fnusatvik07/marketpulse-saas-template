"""Tenant routes — require a logged-in user (JWT)."""
from fastapi import APIRouter, Depends, HTTPException

from .. import db
from ..config import settings
from ..models import MeOut, PlanUpdate, Tenant, UsageOut
from ..security import get_current_tenant, get_current_user
from ..services import tenants as tenant_svc
from ..services import usage as usage_svc

router = APIRouter(tags=["tenant"])


@router.get("/me", response_model=MeOut)
def me(user: dict = Depends(get_current_user)):
    """The logged-in user's identity + whether they're an admin (drives the UI)."""
    email = user.get("email")
    return {"email": email, "is_admin": (email or "").lower() in settings.admin_email_set}


@router.get("/me/tenant", response_model=Tenant)
def my_tenant(tenant: dict = Depends(get_current_tenant)):
    """Return the caller's tenant (auto-created on first login)."""
    return tenant


@router.get("/me/usage", response_model=UsageOut)
def my_usage(tenant: dict = Depends(get_current_tenant)):
    """Today's usage vs the tenant's daily quota."""
    with db.pool.connection() as conn:
        used = usage_svc.usage_today(conn, tenant["id"])
    return {"used": used, "limit": tenant["daily_quota"], "plan": tenant["plan"]}


@router.get("/me/usage/series")
def my_usage_series(tenant: dict = Depends(get_current_tenant)):
    """Per-day usage for the last 14 days."""
    with db.pool.connection() as conn:
        return usage_svc.usage_series(conn, tenant["id"], days=14)


@router.post("/me/plan", response_model=Tenant)
def change_plan(body: PlanUpdate, tenant: dict = Depends(get_current_tenant)):
    """Demo 'upgrade/downgrade': flip the plan (and its quota). In production a
    payment webhook would call this; here the dashboard does, with no real charge."""
    if body.plan not in tenant_svc.PLAN_QUOTAS:
        raise HTTPException(status_code=400, detail=f"Unknown plan '{body.plan}'")
    with db.pool.connection() as conn:
        return tenant_svc.set_plan(conn, tenant["id"], body.plan)
