# Building an AI SaaS from Scratch — Course Plan

**What we build:** a **SaaS product** around an AI market-intelligence agent. Customers
sign up, log in (authentication), and get an **API key** so they can call our extraction
API *from their own backend* — plus a developer/dashboard view to manage keys and watch
usage. Every call costs us Oxylabs credits, so tenants have **daily rate limits**.

**The prototype/seed:** the `marketpulse` reference project — a working single-user agent
that scrapes Amazon via Oxylabs and answers on a dashboard. We mine its **agent prompt and
tool designs** (the hard, valuable part) and wrap them in the SaaS scaffolding the prototype
never had: auth, API keys, tenancy, rate limits, deploy.

The class builds this **from scratch, infra first**, with Claude Code doing the coding from
the prompts in `PROMPT_PACK.md`.

---

## The teaching thesis

> Infra and backend are boring to students until they see *why* they exist.
> So we build the plumbing first on **real** services (Supabase, Cloud Run, GitHub Actions),
> prove CI/CD works with a trivial change, and only *then* pour the interesting AI features
> into a pipeline that's already live. Every phase ends with a commit that auto-deploys.

**Two auth stories students will understand by the end:**
- **The agent's own credential** — the app authenticates to Oxylabs (upstream) to scrape.
- **(Stretch) Your customers' credentials** — turning this into a multi-tenant SaaS where
  strangers sign up (JWT via Supabase Auth), mint an **API key**, and get **daily rate
  limits** because every call costs *you* Oxylabs credits.

---

## Tech stack (locked)

| Layer | Choice | Why |
|---|---|---|
| Backend | **Python + FastAPI** | Clean API product; the AI/agent ecosystem lives here |
| Agent | **LangGraph** (ReAct + a hand-built summarization node) | Teaches tools, memory, checkpointers |
| Scraping | **Oxylabs Web Scraper API** (mock-mode fixtures when no key) | Real upstream = real reason for rate limits |
| LLM | **OpenAI** (`gpt-4o-mini` default) | Cheap, tool-calling |
| Database | **Supabase** (managed Postgres) | Real Postgres + Auth in one; created live in class |
| Frontend | **React + Vite** | Pure dashboard SPA |
| Deploy | **Google Cloud Run** | Genuine free tier, scale-to-zero, container deploy |
| CI/CD | **GitHub Actions** | Push → build → deploy |

---

## Build order (infra first, features second)

### Phase 0 — Repo & Claude Code setup
Teach how Claude Code is *configured* before writing a line of product code.
- `CLAUDE.md` (project memory), `.claude/rules/` (coding rules), `.gitignore`, `.env.example`
- Skeleton: `backend/` (uv) + `frontend/` (vite) + `docs/`
- **Secrets lesson:** `.env` is git-ignored; rotate any key that ever hit a screen-share.
- **Ends with:** first commit pushed to GitHub.

### Phase 1 — Infra (Supabase)
- Create a Supabase project live. Grab the Postgres connection string.
- `backend/config.py` reads everything from `.env`.
- `backend/memory.py` = a checkpointer factory pointed at Supabase Postgres.
- Prove it: a one-tool "hello" agent whose memory survives a server restart (checkpointer).
- **Ends with:** commit; memory rows visible in the Supabase table editor.

### Phase 2 — CI/CD (Cloud Run)
- `Dockerfile` for backend, `Dockerfile` for frontend.
- GitHub Actions workflow: build image → push → deploy to Cloud Run.
- Push a trivial change; watch it deploy automatically. **This is the "it's syncing!" demo.**
- **Ends with:** a public URL that redeploys on every push.

### Phase 3 — The AI features (the actual agent)
Built from `PROMPT_PACK.md`, one tool at a time:
1. `search_products` → 2. `get_product_details` → 3. `find_competitors` → 4. `download_product_images`
5. The graph: ReAct loop + summarization node (short-term memory).
6. `api.py`: `/chat`, `/threads`, `/health`, marketplace switching.
7. React dashboard: chat, product cards, market-overview analytics, image gallery, running-summary panel.
- **Ends with:** the full product deployed and demo-able.

### Phase 4 — SaaS-ify it (the eventual goal)
Turn the single-user app into a tenant product:
- Supabase Auth → sign-up / login (JWT) in React.
- Tables: `tenants`, `api_keys` (store a **hash**, show the raw key once), `usage_logs` — all with **Row-Level Security**.
- A public `POST /v1/extract` guarded by API key + **per-tenant daily quota**.
- A usage view in the dashboard.
- **Ends with:** a stranger can sign up, mint a key, call the API, and hit a rate limit.

---

## What we mined from the reference project

The `marketpulse` codebase gave us the two things worth reusing verbatim:
1. **The agent system prompt** — persona + rules (see `PROMPT_PACK.md §1`).
2. **The 4 tool contracts** — their LLM-facing docstrings *are* the tool-selection prompts (`PROMPT_PACK.md §2`).

Everything else (infra, CI/CD, the SaaS layer) students build fresh with Claude Code.
