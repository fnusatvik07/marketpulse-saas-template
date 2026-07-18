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
