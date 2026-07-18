"""Pydantic models for API responses."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class Tenant(BaseModel):
    id: UUID
    owner_id: UUID
    name: str
    plan: str
    daily_quota: int
    created_at: datetime


class User(BaseModel):
    id: str
    email: str | None = None


class ApiKeyCreate(BaseModel):
    name: str


class ApiKeyOut(BaseModel):
    id: UUID
    name: str
    key_prefix: str
    last_used_at: datetime | None = None
    revoked: bool
    created_at: datetime
    used_today: int = 0


class ApiKeyCreated(ApiKeyOut):
    key: str  # the raw key, returned exactly once at creation


class UsageOut(BaseModel):
    used: int
    limit: int
    plan: str


class PlanUpdate(BaseModel):
    plan: str


class SignupRequest(BaseModel):
    email: str
    password: str


class ExtractRequest(BaseModel):
    query: str
    marketplace: str = "in"


class MeOut(BaseModel):
    email: str | None = None
    is_admin: bool = False


class AdminTenant(BaseModel):
    id: UUID
    name: str
    plan: str
    daily_quota: int
    created_at: datetime
    owner_email: str | None = None
    used_today: int
    active_keys: int
