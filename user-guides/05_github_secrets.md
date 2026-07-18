# 05 — GitHub Actions secrets (the master list)

**What it's for:** the deploy pipeline (`.github/workflows/deploy.yml`) runs on every push
to `main`. It reads all of its credentials from **GitHub Actions secrets** — never from the
repo. This file is the **complete list** of every secret the workflow reads, and where each
one comes from.

> None of these live in the code or in `.env`. `.env` is for *local* dev only; GitHub
> secrets are for *production* (Cloud Run). The values are the same; the storage differs.

---

## Where to add them

1. Open your repo on **https://github.com**.
2. **Settings** (repo top bar) → left sidebar **Secrets and variables → Actions**.
3. Tab **Secrets** → **New repository secret**.
4. Enter the **Name** exactly as in the table below (case-sensitive) and paste the **Value**.
5. **Add secret**. Repeat for each row.

> After saving you can't view a secret's value again (only overwrite it) — that's normal.

---

## The complete secret table

Every name below appears as `${{ secrets.NAME }}` in `deploy.yml`.

| GitHub secret | Value / where to get it | Guide | Required? |
|---|---|---|---|
| `GCP_SA_KEY` | full JSON key of the `gh-deployer` service account | `04_google_cloud.md` | **Yes** |
| `GCP_PROJECT_ID` | your GCP project ID, e.g. `mydemo-project-502810` | `04_google_cloud.md` | **Yes** |
| `GCP_REGION` | e.g. `us-central1` | `04_google_cloud.md` | **Yes** |
| `GCP_AR_REPO` | Artifact Registry repo name, e.g. `app-images` | `04_google_cloud.md` | **Yes** |
| `GCP_SERVICE` | Cloud Run backend service name, e.g. `marketpulse-api` | `04_google_cloud.md` | **Yes** |
| `SUPABASE_URL` | Project URL (`https://xxxx.supabase.co`) | `01_supabase.md` | **Yes** |
| `SUPABASE_ANON_KEY` | `anon` `public` key (`eyJ...`) | `01_supabase.md` | **Yes** |
| `SUPABASE_SERVICE_ROLE_KEY` | `service_role` `secret` key (`eyJ...`) | `01_supabase.md` | **Yes** |
| `SUPABASE_JWT_SECRET` | JWT Secret (Settings → API → JWT) | `01_supabase.md` | **Yes** |
| `POSTGRES_URI` | **Session pooler** connection string (IPv4) | `01_supabase.md` | **Yes** |
| `OPENAI_API_KEY` | OpenAI secret key (`sk-proj-...`) | `02_openai.md` | **Yes** (for AI) |
| `OXYLABS_USERNAME` | Oxylabs API username | `03_oxylabs.md` | Optional (blank = MOCK) |
| `OXYLABS_PASSWORD` | Oxylabs API password | `03_oxylabs.md` | Optional (blank = MOCK) |
| `LANGSMITH_TRACING` | `true` or `false` | `06_langsmith.md` | Optional |
| `LANGSMITH_ENDPOINT` | `https://api.smith.langchain.com` | `06_langsmith.md` | Optional |
| `LANGSMITH_API_KEY` | LangSmith API key (`lsv2_...`) | `06_langsmith.md` | Optional |
| `LANGSMITH_PROJECT` | project name, e.g. `marketpulse` | `06_langsmith.md` | Optional |
| `ADMIN_EMAILS` | comma-separated admin emails | this file (below) | Optional |

> **Optional secrets:** you can leave optional ones empty, but it's cleanest to still
> **create the secret with an empty (or default) value** so the workflow line doesn't inject
> a stray value. Empty Oxylabs → MOCK mode. Empty LangSmith key → tracing off.

---

## About `ADMIN_EMAILS`

- **What it's for:** the backend (`backend/app/config.py`) treats these emails as admins.
  It's a comma-separated list, e.g. `alice@example.com,bob@example.com`.
- **Value:** just type the email(s) of whoever should have admin rights (typically your own
  login email).
- Maps to `.env` var `ADMIN_EMAILS` and GitHub secret `ADMIN_EMAILS`.

---

## What is NOT a secret (handled by the workflow)

- **`VITE_API_URL`** — the frontend's backend URL. It is **hardcoded** as a build arg in
  `deploy.yml`. If your backend URL changes, edit that line in the workflow.
- **`VITE_SUPABASE_URL` / `VITE_SUPABASE_ANON_KEY`** — the frontend build **reuses** the
  `SUPABASE_URL` and `SUPABASE_ANON_KEY` secrets above; you do **not** add separate `VITE_`
  secrets.
- **`marketpulse-web`** — the frontend Cloud Run service name is hardcoded in the workflow.

---

## ✅ Verify it works

1. **Count check:** the Settings → Secrets → Actions page should list all the **Yes** rows
   above (13 required) plus any optional ones you added.
2. **Trigger a deploy:** push any commit to `main` → **Actions** tab → open the run.
   - A fully green run that prints two `*.run.app` URLs (backend + frontend) means all
     secrets resolved.
   - If a step logs an empty/`***`-only value where a real one belongs, that secret is
     missing or misnamed — names are **case-sensitive** and must match exactly.
3. Visit `<backend-url>/health` → `{"status":"ok"}`, then log in on the frontend to confirm
   the Supabase secrets flowed through.
