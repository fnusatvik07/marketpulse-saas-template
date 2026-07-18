# Database rules (Postgres / Supabase)

- **Every table has Row-Level Security enabled.** After `create table`, add
  `alter table public.<t> enable row level security;` plus explicit policies. No table ships without RLS.
- **Tenancy is scoped by `owner_id` / `tenant_id`.**
  - `tenants.owner_id` = the Supabase `auth.users` id; policies use `owner_id = (select auth.uid())`.
  - Child tables (`api_keys`, `usage_logs`) scope through their `tenant_id` back to a tenant the caller owns (`exists (select 1 from public.tenants t where t.id = <table>.tenant_id and t.owner_id = (select auth.uid()))`).
  - `tenants` has a `unique (owner_id)` constraint — one tenant per owner; create tenants with `on conflict (owner_id) do update` so concurrent first-logins don't duplicate.
- **Store hashes, not secrets.** API keys live as `key_hash` (sha256) + a short `key_prefix` — never the raw key. Same for any future credential.
- **Migrations are checked in and forward-only.** Add a new numbered file in `supabase/migrations/` (`000N_description.sql`); never edit or delete an applied migration — write a new one to change schema.
- SQL security-definer/invoker functions set `search_path = ''` and fully-qualify names (`public.*`), like `public.usage_today`.
- **Connect via the session pooler** from serverless/Cloud Run (`POSTGRES_URI`); the backend pool is intentionally small (`min_size=1, max_size=5`) to fit Cloud Run + pooler limits.
- The backend connects with full DB privileges (trusted server) — so it must **also** scope every query by `tenant_id`/`owner_id` in SQL. RLS protects the anon/public key path; app SQL is the second line of defense.
