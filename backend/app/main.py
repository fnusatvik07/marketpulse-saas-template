"""MarketPulse API.

Level 1: /health only (proved the CI/CD pipeline).
Level 3: FastAPI wired to Supabase Postgres (connection pool + tenant service).
Level 4: Supabase-JWT auth + auto-provisioned tenants.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import db
from .routers import admin, api_keys, auth, health, tenants, v1


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Open the DB pool on startup, close it on shutdown.
    db.init_pool()
    yield
    db.close_pool()


app = FastAPI(title="MarketPulse API", lifespan=lifespan)

# The React dashboard (a separate origin) calls this API from the browser.
# Tighten allow_origins to your frontend URL before production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(tenants.router)
app.include_router(api_keys.router)
app.include_router(admin.router)
app.include_router(v1.router)
