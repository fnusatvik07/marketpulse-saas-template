# Build Log — what we did, in order (teaching walkthrough)

A chronological log of the actual build, with the **prompt to give** at each step, what
gets built, gotchas we hit live, and how to **demo** it. Everything auto-deploys to Cloud
Run on `git push`. Live URL: `https://marketpulse-api-ksfsz3ypwa-uc.a.run.app`.

---

## Level 0 — Repo & Claude setup  ✅
**Prompt:** see [`../prompts/00_repo_and_claude_setup.md`](../prompts/00_repo_and_claude_setup.md).
**Built:** `backend/` skeleton, `CLAUDE.md`, `.claude/rules/`, `.gitignore`, `GET /health`.
**Demo:** show `CLAUDE.md` + rules — "this is how we configure the AI before coding."

## Level 1 — CI/CD pipeline  ✅
**Prompt/runbook:** [`../prompts/01_cicd_pipeline.md`](../prompts/01_cicd_pipeline.md) ·
student guide [`CICD_SETUP_GUIDE.md`](CICD_SETUP_GUIDE.md).
**Built:** Dockerfile + `.github/workflows/deploy.yml` (build → Artifact Registry → Cloud Run).
**Secrets:** `GCP_SA_KEY` (real) + `GCP_PROJECT_ID/REGION/AR_REPO/SERVICE`.
**Gotchas:** you must add ALL config secrets (a blank `GCP_REGION` breaks the docker command);
Artifact Registry repo + the SA's 3 IAM roles must exist first.
**Demo:** change the `/health` message → `git push` → watch Actions redeploy → refresh URL.

## Level 2 — Supabase database  ✅
**Prompt:** [`../prompts/02_infra_supabase.md`](../prompts/02_infra_supabase.md) ·
design walkthrough [`DATABASE_DESIGN.md`](DATABASE_DESIGN.md).
**Built:** `tenants`, `api_keys`, `usage_logs` + RLS + `usage_today()` (applied via Supabase MCP).
**Secrets added:** `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`,
`SUPABASE_JWT_SECRET`, `POSTGRES_URI` (all in GitHub + local `.env`).
**Gotchas:**
- Use the **Session pooler** connection string (IPv4), not the direct `db.*` host (IPv6-only).
- Run `get_advisors(security)` after DDL — it confirms RLS is on.
**Demo:** open the Supabase table editor; show the 3 tables + "RLS enabled" badge.

## Level 3 — Backend wired to Supabase  ✅
**Prompt:** [`../prompts/03_backend_design.md`](../prompts/03_backend_design.md).
**Built (`backend/app/`):** `config.py` (env), `db.py` (psycopg pool), `services/tenants.py`,
`routers/health.py` (`/health`, `/health/db`), layered structure (routers→services→db).
**Demo:** hit `/health/db` → `{"db":"ok"}` proves the app reaches Postgres.

## Level 4 — Authentication (login → JWT)  ✅
**Prompt:** [`../prompts/05_authentication.md`](../prompts/05_authentication.md).
**Built:** `security.py` — verifies Supabase user tokens and resolves/creates the tenant;
`routers/tenants.py` `GET /me/tenant` (auto-provisions a tenant on first login).
**Big gotcha (teach this!):** Supabase signs user tokens with **asymmetric keys (ES256)**,
not the legacy HS256 shared secret. So we verify against the project's **JWKS** public keys
(`/auth/v1/.well-known/jwks.json`), not `SUPABASE_JWT_SECRET`. Needs `PyJWT[crypto]`.
**How we tested:** create a real user via the admin API → log in → real ES256 token →
`GET /me/tenant` returns the tenant; a fake token → 401.
**Demo:** in devtools, show the `Authorization: Bearer` token; decode it; call `/me/tenant`.

## Level 5 — API keys + public developer API  ✅
**Prompt:** [`../prompts/06_api_keys.md`](../prompts/06_api_keys.md).
**Built:** `services/api_keys.py` (generate/hash/list/revoke/verify — sha256, raw shown once),
`security.py::require_api_key`, `routers/api_keys.py` (JWT-protected CRUD),
`routers/v1.py` `GET /v1/whoami` (API-key-authed).
**Demo (the money shot):** mint a key in the dashboard → from a *separate terminal*
`curl -H "X-API-Key: mp_live_..." <url>/v1/whoami` → returns the tenant, no login. That's
"call our API from your own backend."

## Level 6 — React dashboard  ✅
**Prompt:** [`../prompts/04_ui_design.md`](../prompts/04_ui_design.md).
**Base:** reused the `marketpulse` frontend (React 18 + Vite + its `styles.css` design
system); stripped the agent screens, kept the design + API-client pattern.
**Built (`frontend/`):** `lib/supabase.js` (Supabase client), `api.js` (attaches the user's
JWT to every call), `App.jsx` (auth gate + nav), `components/{Login,Sidebar,Overview,ApiKeys}.jsx`,
`saas.css`. Config via `VITE_*` env vars.
**Verified in a real browser:** sign in as `student1@example.com` → Overview shows the tenant
(`student1's workspace`, free, quota 100) → API Keys lists keys with last-used times → create a
key shows it **once** with a copy button. All live against the Cloud Run backend + Supabase.
**Run it:** `cd frontend && npm install && npm run dev` → http://localhost:3000
**Not yet deployed** (runs locally against the cloud API). Deploy = a static build behind
nginx on Cloud Run, or a static host — a later step.
**Demo:** log in on screen; open devtools Network to show the `Authorization: Bearer` JWT on
`/me/tenant` and `/api-keys`.

## Level 7 — Rate limiting, usage metering & demo billing  ✅
**Prompt:** [`../prompts/07_rate_limiting_and_usage.md`](../prompts/07_rate_limiting_and_usage.md).
**Built:** `services/usage.py` (log every call, `usage_today`), `security.py::enforce_rate_limit`
(guards `/v1/*`, returns **429** over quota, logs both 200 and 429), `GET /me/usage`,
`POST /me/plan` (demo upgrade). Free quota lowered to **5/day** (`0002_free_quota_5.sql`);
plan→quota map in `services/tenants.py` (`free`=5, `pro`=1000).
**Dashboard:** Overview shows a **plan badge**, **usage bar**, and an **Upgrade → Pay → Pro**
modal (no real charge — clicking Pay calls `POST /me/plan`). A **Downgrade to Free** link resets
the demo.
**The economics (teach this):** the platform's OpenAI/Oxylabs keys are ours; every customer
call spends *our* upstream credits, so `daily_quota` (set by `plan`) caps that spend. "Paid vs
free" is just the `plan` column — no Stripe needed to show the mechanism.
**Demo:** as Free, fire 6 calls to `/v1/whoami` → 6th is **429**. Click **Upgrade → Pay** →
`plan='pro'`, quota 1000 → calls work again. Then `select plan, daily_quota from tenants` —
**one value flipped.** In production a Stripe webhook calls `POST /me/plan` instead of the button.

## Level 8-9 — Deploy the frontend + the real agent  ✅
**Frontend deploy:** `frontend/Dockerfile` (Vite build → nginx on :8080), a `deploy-web` job in
`deploy.yml` deploys a second Cloud Run service **marketpulse-web** with `VITE_*` baked in at
build time. Live: `https://marketpulse-web-ksfsz3ypwa-uc.a.run.app`.
**The agent:** ported the marketpulse agent to `backend/app/agent/` (config, `oxylabs_client.py`,
`tools.py` (4 tools), fixtures, `extract.py`). `POST /v1/extract {query}` runs a LangGraph ReAct
agent (`create_react_agent` + ChatOpenAI), key-authed + rate-limited. **Mock mode** (saved
fixtures) when no Oxylabs creds — works with just the OpenAI key. Prompt/tool docstrings from
`reference/marketpulse_prompts.md`.
**Signup fix:** Supabase requires email confirmation by default, so browser signups couldn't log
in. Added `POST /auth/signup` (service-role admin create with `email_confirm=true`) → immediate
sign-in. Login page gained a **confirm-password** field + **Show/Hide** toggle.
**Demo:** `curl -X POST -H "X-API-Key: KEY" -d '{"query":"top wireless earbuds under 1500"}'
<api>/v1/extract` → returns an answer + structured products. Add Oxylabs creds (GitHub secrets
`OXYLABS_USERNAME`/`PASSWORD`) to go from mock → live Amazon scraping.

---

## The two auth planes (the core lesson)
| | Who | Credential | Used for |
|---|---|---|---|
| Plane 1 | Humans | Supabase **JWT** (login) | the dashboard: manage keys, see usage |
| Plane 2 | Machines | **API key** (`mp_live_…`) | the public `/v1/*` API |

## Next levels
- **7 — Rate limiting:** log every call, enforce `daily_quota`, return `429` over limit.
- **6 — React dashboard:** login, mint keys, watch usage.
- **9 — The agent:** replace the stub with the real Oxylabs + LLM extraction.
