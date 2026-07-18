# 01 — Supabase (database + auth keys)

**What it's for:** Supabase is the app's Postgres database *and* its login/auth system.
From one Supabase project you collect **six** values: the project URL, three API keys,
the JWT secret, and the Postgres connection string.

> All placeholder values below (`https://abcdxyz...`, `eyJ...`, etc.) are fake.
> Never paste a real key into any file that gets committed to git.

---

## Step 1 — Create a Supabase project

1. Go to **https://supabase.com** → **Sign in** (GitHub login is easiest).
2. On the dashboard click **New project**.
3. Fill in:
   - **Organization:** pick or create one (free).
   - **Name:** e.g. `marketpulse`.
   - **Database Password:** click **Generate a password** and **copy it somewhere safe now**
     — you need it for `POSTGRES_URI` in Step 5 and it is not shown again in full.
   - **Region:** pick the one closest to you (or to your Cloud Run region).
   - **Plan:** Free.
4. Click **Create new project** and wait ~2 minutes for it to finish provisioning.

---

## Step 2 — Get the API values (Settings → API)

Click the **gear/⚙ Project Settings** (bottom-left) → **API**.

| On the page | Copy this value | → `.env` var | → GitHub secret |
|---|---|---|---|
| **Project URL** | `https://abcdxyzcompany.supabase.co` | `SUPABASE_URL` | `SUPABASE_URL` |
| **Project API keys → `anon` `public`** | `eyJhbGciOi...` (long) | `SUPABASE_ANON_KEY` | `SUPABASE_ANON_KEY` |
| **Project API keys → `service_role` `secret`** (click **Reveal**) | `eyJhbGciOi...` (long) | `SUPABASE_SERVICE_ROLE_KEY` | `SUPABASE_SERVICE_ROLE_KEY` |

> **anon vs service_role:** the `anon` key is public-safe (it also ships to the browser
> as `VITE_SUPABASE_ANON_KEY`). The `service_role` key bypasses all row-level security —
> treat it like a root password, backend-only, never in frontend code.

> **Newer Supabase UI note:** if you see "Publishable" and "Secret" keys instead of
> `anon`/`service_role`, the classic keys are still under
> **Settings → API → "Legacy API keys" / JWT keys** — use those, since this app's code
> expects the JWT-style `eyJ...` keys.

The same **Project URL** also feeds the frontend:
- `.env` (frontend `.env.local`): `VITE_SUPABASE_URL`
- `.env` (frontend `.env.local`): `VITE_SUPABASE_ANON_KEY` (the same anon key)

---

## Step 3 — Get the JWT secret (Settings → API → JWT)

Still in **Project Settings → API**, scroll to **JWT Settings** (older UI) or
**Settings → API → JWT Keys → "JWT Secret" / Legacy**.

- Copy the **JWT Secret** — a ~40+ character string like `super-secret-jwt-token-abc123...`.

| Copy this value | → `.env` var | → GitHub secret |
|---|---|---|
| **JWT Secret** | `SUPABASE_JWT_SECRET` | `SUPABASE_JWT_SECRET` |

> **What it's for:** the backend uses this secret to verify the auth tokens Supabase issues
> to logged-in users, so it can trust "this request really is from user X".

---

## Step 4 — Get the Postgres connection string (POSTGRES_URI)

This is the one with a trap. **Use the Session pooler, not the direct connection.**

1. On the project, click **Connect** (top bar) — or **Settings → Database**.
2. Find **Connection string** → choose the **Session pooler** tab.
   - It looks like:
     ```
     postgresql://postgres.abcdxyzcompany:[YOUR-PASSWORD]@aws-0-us-east-1.pooler.supabase.com:5432/postgres
     ```
   - Note the host is `...pooler.supabase.com` and the user has a dot:
     `postgres.<project-ref>`.
3. Replace `[YOUR-PASSWORD]` with the **database password** you saved in Step 1.

| Copy this value (password filled in) | → `.env` var | → GitHub secret |
|---|---|---|
| the **Session pooler** connection string | `POSTGRES_URI` | `POSTGRES_URI` |

> ### ⚠️ Why the Session pooler and NOT "Direct connection"
> The **Direct connection** host (`db.<project-ref>.supabase.co`) resolves to an
> **IPv6-only** address. **Google Cloud Run has no IPv6**, so a direct connection
> **fails / times out** in production. The **Session pooler** endpoint
> (`...pooler.supabase.com`) is reachable over **IPv4**, so it works from Cloud Run.
> Always use the Session pooler string for `POSTGRES_URI`.
>
> (The "Transaction pooler" on port `6543` also exists but does not support all
> features/prepared statements; the **Session** pooler on `5432` is the safe pick here.)

---

## Step 5 — Where each value goes

- **Local dev:** paste values into the project root `.env` (copy `.env.example`),
  and the two `VITE_` values into `frontend/.env.local`.
- **Production:** add every value as a **GitHub Actions secret** (see
  `05_github_secrets.md`). The deploy workflow injects them into Cloud Run.

---

## ✅ Verify it works

- **URL/keys quick check** (from a terminal — replace placeholders with your real values):
  ```bash
  curl "https://abcdxyzcompany.supabase.co/rest/v1/" \
    -H "apikey: <YOUR_ANON_KEY>"
  ```
  A JSON response (even an empty `{}` or an OpenAPI spec) means the URL + anon key are valid.
  A `401`/`Invalid API key` means the key is wrong.

- **POSTGRES_URI check** (needs `psql` installed):
  ```bash
  psql "postgresql://postgres.abcdxyzcompany:<YOUR_DB_PASSWORD>@aws-0-us-east-1.pooler.supabase.com:5432/postgres" -c "select 1;"
  ```
  A `1` row back = the connection string is correct. If it **hangs/times out**, you likely
  used the direct `db.*` host (IPv6) — switch to the **Session pooler** host.

- **In the app:** once deployed, sign up / log in through the frontend. A successful login
  (and data saving) confirms the anon key, JWT secret, and Postgres URI are all correct.
