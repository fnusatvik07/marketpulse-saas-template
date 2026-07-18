"""Tenant routes — require a logged-in user (JWT)."""
from fastapi import APIRouter, Depends

from ..models import Tenant
from ..security import get_current_tenant

router = APIRouter(tags=["tenant"])


@router.get("/me/tenant", response_model=Tenant)
def my_tenant(tenant: dict = Depends(get_current_tenant)):
    """Return the caller's tenant (auto-created on first login)."""
    return tenant
