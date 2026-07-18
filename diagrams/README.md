# Architecture Diagrams

Editable **draw.io** files (`.drawio`). Open them in:
- **[diagrams.net](https://app.diagrams.net)** (File → Open), or
- **VS Code** with the *Draw.io Integration* extension (`hediet.vscode-drawio`) — just open the file.

| # | File | What it explains |
|---|---|---|
| 1 | `01_system_architecture.drawio` | The whole system: browser + customer backend → React (Cloud Run) + FastAPI (Cloud Run) → Supabase (Postgres+Auth), Oxylabs, OpenAI; plus the CI/CD path. |
| 2 | `02_authentication_flow.drawio` | Sign-up → login → **JWT** → **JWKS** verification → tenant resolution. The "how does auth work" slide. |
| 3 | `03_database_er.drawio` | ER diagram: `auth.users`, `tenants`, `api_keys`, `usage_logs`, relationships, RLS, `usage_today()`. |
| 4 | `04_roles_admin_vs_customer.drawio` | Role-based access: how `is_admin` splits the customer view from the admin console, and how isolation is enforced. |
| 5 | `05_cicd_deploy_flow.drawio` | The **infra-first order** (repo → CLAUDE/rules → GCP secrets → prove pipeline → build features) and the deploy pipeline (push → Actions → Artifact Registry → 2 Cloud Run services). |

**Teaching order:** 1 (big picture) → 5 (how we set it up, infra-first) → 2 (auth) → 3 (database) → 4 (roles). Pair each with its `concepts/*.md` file.
