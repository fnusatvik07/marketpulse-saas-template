# MarketPulse — Architecture (for the class intro)

Use this for class steps 1–2: explain the product, then show how the pieces fit.

## One-liner
A **SaaS** where customers sign up, mint an **API key**, and call our **AI extraction API**
from their own backend. Inside, a LangGraph agent scrapes Amazon via Oxylabs and answers
market-research questions. Every call is metered and rate-limited because it costs us money.

## The two auth planes (the core idea)
- **Humans → JWT.** Users log into the React dashboard via Supabase Auth; the backend verifies
  the JWT and applies Row-Level Security so a tenant only sees its own data.
- **Machines → API keys.** Customer code calls `POST /v1/extract` with a hashed API key; the
  backend verifies the key, enforces the daily quota, does the work, and logs usage.

## System diagram

```mermaid
flowchart TB
    subgraph Client["Customers"]
      Dev["Developer's backend<br/>(uses API key)"]
      Browser["Browser<br/>(dashboard user)"]
    end

    subgraph Frontend["React + Vite (Cloud Run)"]
      UI["Dashboard: login · playground ·<br/>API keys · usage · docs"]
    end

    subgraph Backend["FastAPI (Cloud Run)"]
      JWTAuth["JWT verify + RLS"]
      KeyAuth["API-key verify"]
      RL["Rate limit + usage log"]
      Agent["LangGraph agent<br/>(ReAct + summarization)"]
    end

    subgraph Data["Supabase (Postgres + Auth)"]
      DB[("tenants · api_keys ·<br/>usage_logs · checkpoints")]
      AuthSvc["Supabase Auth"]
    end

    Ext["Oxylabs Web Scraper API<br/>+ OpenAI"]

    Browser --> UI --> JWTAuth --> DB
    UI -. login .-> AuthSvc
    Dev -->|API key| KeyAuth --> RL --> Agent
    Agent --> Ext
    Agent --> DB
    RL --> DB
```

## Request lifecycles
- **Dashboard call:** Browser → JWT → RLS-scoped read/write in Postgres.
- **Public API call:** Customer code → API key verify → quota check → agent (Oxylabs + OpenAI)
  → response → usage logged. Over quota ⇒ `429`.

## Build order (why infra first)
`GitHub repo → CLAUDE.md + rules → CI/CD pipeline → deploy a bare /health → prove it syncs →
then build features into the live pipeline.` See `../prompts/CLASS_FLOW.md`.

## Components at a glance
| Piece | Tech | Role |
|---|---|---|
| Dashboard | React + Vite | Login, playground, key management, usage, docs |
| API | FastAPI | Auth, rate limiting, the `/v1/extract` product endpoint |
| Agent | LangGraph + OpenAI | Tool-using ReAct loop + conversation memory |
| Scraping | Oxylabs (mock fallback) | Live Amazon data |
| Database + Auth | Supabase (Postgres) | Tenancy (RLS), API keys, usage, agent memory |
| Deploy / CI-CD | Cloud Run + GitHub Actions | Push → build → auto-deploy |
