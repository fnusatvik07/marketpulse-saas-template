# Backend rules (FastAPI / Python)

Architecture: **routers → services → `db.py` pool**. Keep the layers separate.

## Routers (`app/routers/*.py`)
- Thin. A route does: declare an auth dependency, open a connection, call a service, return.
- **No SQL in routers.** If you're writing `cur.execute`, you're in the wrong file — move it to `services/`.
- Type all I/O with Pydantic: request bodies as models, responses via `response_model=`.
- Raise `HTTPException` for client-facing errors (`401`, `403`, `404`, `429`, `400`).
- Open connections with `with db.pool.connection() as conn:` and pass `conn` into the service.
- Mount new routers in `app/main.py` via `app.include_router(...)`.

## Services (`app/services/*.py`)
- **All SQL and business logic live here.** Each function takes `conn: Connection` as its first arg.
- Use psycopg 3 parameterized queries (`%s` placeholders + a params tuple) — never f-string user data into SQL.
- Rows come back as dicts (`dict_row` is set on the pool); return dicts / lists of dicts.
- Always scope tenant-owned queries by `tenant_id` / `owner_id` (defense in depth alongside RLS).
- Keep a `_COLUMNS` / `_META` constant per table for consistent SELECT/RETURNING lists.

## Config (`app/config.py`)
- Config is read **once from the environment** via `pydantic-settings` (`settings`). Never call `os.getenv` scattered through the app, and never hardcode a secret.
- Add a new setting as a typed field on `Settings` with a safe default, then reference `settings.<name>`.

## Auth (`app/security.py`)
- Auth is done with FastAPI **dependencies**, not inline checks:
  - `get_current_user` / `get_current_tenant` / `get_current_admin` — human (JWT) routes.
  - `require_api_key` → `enforce_rate_limit` — the public `/v1` API (machine, API-key auth).
- Verify Supabase JWTs against the JWKS endpoint (`ES256`/`RS256`), audience `authenticated`.

## Data / pool
- One shared `ConnectionPool` (opened in `main.py` lifespan). Don't create ad-hoc connections.
- Pool is `autocommit=True` with `dict_row` — write SQL accordingly.

## Agent (`app/agent/`)
- Agent tools **return errors, never raise** — wrap tool bodies with the `@safe` decorator so a failure returns `json.dumps({"error": ...})` instead of breaking the ReAct turn.
- Tool docstrings are the LLM prompt: keep them precise. Tools return compact JSON strings.
- The extraction stack is imported lazily in `routers/v1.py` — keep it out of module import time.
