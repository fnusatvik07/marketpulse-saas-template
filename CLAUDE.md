# MarketPulse — Project Memory

MarketPulse is a multi-tenant AI SaaS: customers sign up, mint API keys, and call
an Amazon market-research agent (`POST /v1/extract`) that scrapes products, prices,
and competitors and returns an LLM-written analysis plus structured data.
Every tenant gets a plan (`free` = 5 calls/day, `pro` = 1000/day); the free tier is
rate-limited per day to cap our upstream (Oxylabs/OpenAI) spend.

## Tech stack

| Layer      | Choice                                                                 |
|------------|-----------------------------------------------------------------------|
| Backend    | FastAPI (Python 3.12), thin routers → services → `db.py` psycopg pool  |
| Data access| psycopg 3 (`ConnectionPool`, `dict_row`, `autocommit`)                 |
| Models     | Pydantic v2 for request/response I/O; config via `pydantic-settings`   |
| Agent      | LangGraph `create_react_agent` + `langchain-openai` (`gpt-4o-mini`)    |
| Scraping   | Oxylabs Realtime API (auto-falls back to mock fixtures with no creds)  |
| Auth       | Supabase JWT (JWKS/ES256) for humans; hashed API keys for machines     |
| Database   | Supabase Postgres + Row-Level Security; SQL migrations checked in      |
| Frontend   | React 18 + Vite 6, function components, `@supabase/supabase-js`         |
| Deploy     | GitHub Actions → Docker → Google Cloud Run (backend + web services)    |

## Monorepo layout

```
backend/
  app/
    main.py            # FastAPI app, lifespan opens/closes the DB pool, mounts routers
    config.py          # pydantic-settings Settings, read once from env
    db.py              # psycopg ConnectionPool (dict_row, autocommit)
    security.py        # JWT verify (JWKS) + API-key/rate-limit dependencies
    models.py          # Pydantic request/response models
    routers/           # thin HTTP layer — no SQL here (auth, tenants, api_keys, admin, v1, health)
    services/          # ALL SQL + business logic (tenants, api_keys, usage, admin)
    agent/             # the Amazon extraction agent (extract, tools, oxylabs_client, config, fixtures)
  requirements.txt     # pinned deps
  Dockerfile           # python:3.12-slim, uvicorn
frontend/
  src/
    api.js             # the ONLY place backend calls happen (attaches Supabase JWT)
    lib/supabase.js    # Supabase client (public url + anon key)
    App.jsx, main.jsx, components/*.jsx
  vite.config.js       # dev server on :3000
supabase/migrations/   # forward-only .sql (schema + RLS)
.github/workflows/deploy.yml
```

## Run locally

**Backend** (from `backend/`):
```bash
python -m venv .venv && source .venv/bin/activate   # or: uv venv && source .venv/bin/activate
pip install -r requirements.txt                     # or: uv pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080           # http://localhost:8080/health
```
Copy `.env.example` → project-root `.env` first. Without Oxylabs creds the agent runs
in mock mode (fixtures), so `/v1/extract` works with only an `OPENAI_API_KEY`.

**Frontend** (from `frontend/`):
```bash
npm install
cp .env.example .env.local   # fill in VITE_* values
npm run dev                  # http://localhost:3000
```

## Environment variables

Backend (root `.env`, injected as Cloud Run env vars in prod):

| Var                         | Purpose                                                        |
|-----------------------------|----------------------------------------------------------------|
| `SUPABASE_URL`              | Supabase project URL (JWKS + admin API base)                   |
| `SUPABASE_ANON_KEY`         | Public anon key (sent as `apikey` header to JWKS)              |
| `SUPABASE_SERVICE_ROLE_KEY` | Service-role key — server-only, used by `/auth/signup` admin API|
| `SUPABASE_JWT_SECRET`       | Supabase JWT secret (reserved for HS verification paths)       |
| `POSTGRES_URI`              | Postgres connection string for the psycopg pool (session pooler)|
| `OPENAI_API_KEY`            | LLM key for the extraction agent                               |
| `OPENAI_MODEL`              | Optional, default `gpt-4o-mini`                                |
| `OXYLABS_USERNAME`          | Oxylabs Realtime user (optional — omit to force mock mode)     |
| `OXYLABS_PASSWORD`          | Oxylabs Realtime password (optional)                           |
| `OXYLABS_MOCK`              | Optional, `true` forces fixture mode                           |
| `AMAZON_DOMAIN`             | Optional default marketplace (`in`, `com`, …), default `in`    |
| `DOWNLOADS_DIR`             | Optional image download dir, default `/tmp/mp-downloads`       |
| `LANGSMITH_TRACING`         | `true`/`false` LangSmith tracing toggle                        |
| `LANGSMITH_ENDPOINT`        | LangSmith endpoint URL                                         |
| `LANGSMITH_API_KEY`         | LangSmith API key (enables tracing when set)                   |
| `LANGSMITH_PROJECT`         | LangSmith project name, default `marketpulse`                  |
| `ADMIN_EMAILS`              | Comma-separated emails granted admin (cross-tenant) access     |
| `PORT`                      | Server port, default `8080` (Cloud Run injects it)             |

Frontend (`frontend/.env.local`) — only `VITE_*` reach the browser, all public-safe:

| Var                      | Purpose                                  |
|--------------------------|------------------------------------------|
| `VITE_API_URL`           | Backend base URL (default `http://localhost:8080`) |
| `VITE_SUPABASE_URL`      | Supabase project URL                     |
| `VITE_SUPABASE_ANON_KEY` | Supabase anon key (public)               |

## Golden rules

- **Typed Python**: type every function signature and Pydantic model; routers declare `response_model`.
- **SQL only in `services/`** — routers stay thin (auth dependency → call a service → return). Never write SQL in a router or in `agent/`.
- **Secrets only in env** — never hardcode keys; read them through `config.settings` (backend) or `import.meta.env` (frontend). Never commit `.env`.
- **RLS for tenancy** — every tenant-owned table has Row-Level Security; server code also scopes every query by `tenant_id`/`owner_id`.
- **Store hashes, not secrets** — API keys are shown once, stored as sha256 hash + short prefix.
- **Conventional commits** (`feat:`, `fix:`, `chore:`, `docs:`…). Branch off `main`.
- **The human is the commit author** — never author or co-author commits as Claude/an AI.
- **Frontend talks to the backend only through `src/api.js`** (it attaches the JWT).
