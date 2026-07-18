# MarketPulse — AI SaaS Starter (class template)

A complete, deployed **multi-tenant AI SaaS** you can teach or fork. Customers sign up, get
an **API key**, and call an AI **Amazon market-research agent** from their own backend —
metered, rate-limited, with a **customer dashboard** and an **admin console**.

> Built live in class: repo → infra → CI/CD → backend → UI → auth → API keys → usage/billing
> → admin → the AI agent. Every `git push` auto-deploys to Google Cloud Run.

## 🔗 Live demo
- **Dashboard:** https://marketpulse-web-ksfsz3ypwa-uc.a.run.app
- **API:** https://marketpulse-api-ksfsz3ypwa-uc.a.run.app

## 📸 Screenshots
| Dashboard + API keys | Playground (live) | Admin console |
|---|---|---|
| ![keys](docs/screenshots/01-dashboard-api-keys.jpg) | ![playground](docs/screenshots/04-playground-live.jpg) | ![admin](docs/screenshots/05-admin-console.jpg) |

## 🧱 Tech stack
| Layer | Tech |
|---|---|
| Backend | Python **FastAPI**, **LangGraph** agent, **Oxylabs** (mock fallback), **OpenAI**, **LangSmith** tracing |
| Database + Auth | **Supabase** (Postgres + RLS + Auth) |
| Frontend | **React 18 + Vite** |
| Deploy / CI-CD | **Google Cloud Run** + **GitHub Actions** |

## 📂 Repository layout
```
backend/     FastAPI app (routers → services → db), the LangGraph agent (backend/app/agent)
frontend/    React + Vite dashboard (Overview, Playground, API Keys, API, Admin)
supabase/    SQL migrations (schema + RLS + rate-limit function)
diagrams/    draw.io architecture diagrams (open in diagrams.net or the VS Code draw.io ext)
concepts/    teaching docs per concept, with real data examples
prompts/     the paste-ready prompt for each build step (+ STEP_BY_STEP class run-of-show)
user-guides/ how to get every credential (Supabase, OpenAI, Oxylabs, Google Cloud, GitHub, LangSmith)
docs/        build log, database design, CI/CD setup guide, screenshots
.claude/     CLAUDE.md project memory + coding rules
```

## 🚀 Quickstart (local)
```bash
# 1. Secrets — copy and fill (see user-guides/ for how to get each value)
cp .env.example .env
# 2. Backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080          # → http://localhost:8080/health
# 3. Frontend (new terminal)
cd frontend && cp .env.example .env.local && npm install && npm run dev   # → http://localhost:3000
```
The database is Supabase — apply `supabase/migrations/*.sql` in the Supabase SQL editor.
Deploy is automatic: push to `main` → GitHub Actions builds and ships both Cloud Run services.

## 🎓 Teaching this in a class
- **Run-of-show:** [`prompts/STEP_BY_STEP.md`](prompts/STEP_BY_STEP.md) — the 14 steps, each mapped to a prompt.
- **Diagrams:** [`diagrams/`](diagrams/) — system architecture, auth flow, database ER, roles, CI/CD.
- **Concepts:** [`concepts/`](concepts/) — auth, DB, API keys, usage/rate-limit, admin-vs-customer, the agent, billing (with real DB rows).
- **Credential guides:** [`user-guides/`](user-guides/).
- **Build log:** [`docs/BUILD_LOG.md`](docs/BUILD_LOG.md).

## 🔑 Roles
- **Customer:** signs up, mints keys, calls `/v1/extract`, watches usage. Free = 5 req/day.
- **Admin:** any email in `ADMIN_EMAILS` gets the **Admin** tab — see all tenants, upgrade anyone.

## 🔐 Environment variables
See [`.env.example`](.env.example) for the full list and [`user-guides/`](user-guides/) for how to obtain each. Secrets live only in `.env` (git-ignored) and GitHub Secrets → Cloud Run env — never in code.
