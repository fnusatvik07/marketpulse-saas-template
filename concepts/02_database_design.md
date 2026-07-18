# 02 — Database design (the 3 tables + auth.users)

## The concept
The whole SaaS runs on **Supabase Postgres**. Supabase gives us `auth.users` for
free (every signed-up person). We add **three** tables in the `public` schema. The
schema is one migration file, `supabase/migrations/0001_init.sql`.

```
auth.users (Supabase)        ← every signed-up person
     │ 1
     │ owns  (exactly one in our design)
     ▼
public.tenants               ← a customer's "workspace" (the billing unit)
     │ 1
     ├──────────────┐
     ▼ many         ▼ many
public.api_keys    public.usage_logs
```

## auth.users (managed by Supabase)
We don't create this table — Supabase owns it. It holds `id` (uuid), `email`,
hashed password, `email_confirmed_at`, etc. Our `tenants.owner_id` is a **foreign
key** into it. Admin queries join to it to show owner emails
(`services/admin.py` does `join auth.users u on u.id = t.owner_id`).

## Table 1 — `tenants` (the customer / workspace)
Defined in `0001_init.sql`; `daily_quota` default was lowered from 100 → **5** by
`0002_free_quota_5.sql`; a unique constraint on `owner_id` was added by
`0003_one_tenant_per_owner.sql`.

| column | type | notes |
|---|---|---|
| `id` | uuid PK, `gen_random_uuid()` | tenant id |
| `owner_id` | uuid → `auth.users(id)` **UNIQUE** | which user owns it (one tenant per user) |
| `name` | text | display name |
| `plan` | text, default `'free'` | `free` or `pro` |
| `daily_quota` | int, default `5` | max API calls/day |
| `created_at` | timestamptz, default `now()` | — |

**Example row:**
```
id          = 2b4c8e10-7d3a-4f9b-8a1c-9e0f2d5b6a71
owner_id    = 6f5a2e1c-9b3d-4a7e-8c21-1f0a4d9e2b77   → student1@example.com
name        = student1's workspace
plan        = free
daily_quota = 5
created_at  = 2026-07-18 09:14:22+00
```

> **Teaching point:** `owner_id` is a **foreign key to `auth.users`**, so a fake
> user id is physically rejected — a tenant always maps to a real person.

## Table 2 — `api_keys` (machine credentials)
| column | type | notes |
|---|---|---|
| `id` | uuid PK | — |
| `tenant_id` | uuid → `tenants(id)` | owning customer |
| `name` | text | user's label |
| `key_prefix` | text | first ~12 chars — safe to show in a list |
| `key_hash` | text | **sha256 of the raw key** — never the raw key |
| `last_used_at` | timestamptz (nullable) | stamped on every verified call |
| `revoked` | boolean, default `false` | soft-delete |
| `created_at` | timestamptz, default `now()` | — |

**Example row:**
```
id           = a7c1f2d4-3e5b-4c8a-9f01-2b3c4d5e6f70
tenant_id    = 2b4c8e10-7d3a-4f9b-8a1c-9e0f2d5b6a71
name         = production
key_prefix   = mp_live_Qx9
key_hash     = 9f2c1e77...c4a  (64 hex chars — sha256, never the raw key)
last_used_at = 2026-07-18 10:05:41+00
revoked      = false
created_at   = 2026-07-18 09:20:03+00
```

> **Teaching point:** we store only the **hash**. If the DB leaks, the keys are
> useless; even we can't recover a lost key — the customer rolls a new one. Same
> idea as password hashing. (Details in `03_api_keys.md`.)

## Table 3 — `usage_logs` (metering)
| column | type | notes |
|---|---|---|
| `id` | bigint identity PK | — |
| `tenant_id` | uuid → `tenants(id)` | who made the call |
| `api_key_id` | uuid → `api_keys(id)` `on delete set null` | which key |
| `endpoint` | text | e.g. `/v1/extract` |
| `status_code` | int | `200`, `429`, … |
| `created_at` | timestamptz, default `now()` | indexed with `tenant_id` |

**Example rows (three calls, the 3rd blocked once quota is hit):**
```
id | tenant_id  | api_key_id | endpoint     | status_code | created_at
 1 | 2b4c8e10.. | a7c1f2d4.. | /v1/extract  | 200         | 2026-07-18 10:00:11+00
 2 | 2b4c8e10.. | a7c1f2d4.. | /v1/extract  | 200         | 2026-07-18 10:02:47+00
 3 | 2b4c8e10.. | a7c1f2d4.. | /v1/whoami   | 429         | 2026-07-18 10:03:05+00
```
One row per API call — this powers both rate limiting and the usage dashboard.

## Row-Level Security (the multi-tenant guarantee)
RLS is turned **ON** for all three tables in `0001_init.sql`. The policies say
*a logged-in user can only touch rows belonging to their own tenant*, enforced by
**Postgres itself** — tenant A physically cannot read tenant B's rows.

```sql
-- supabase/migrations/0001_init.sql
create policy tenants_select on public.tenants for select to authenticated
    using (owner_id = (select auth.uid()));

create policy api_keys_all on public.api_keys for all to authenticated
    using (exists (select 1 from public.tenants t
                   where t.id = api_keys.tenant_id and t.owner_id = (select auth.uid())));

create policy usage_logs_select on public.usage_logs for select to authenticated
    using (exists (select 1 from public.tenants t
                   where t.id = usage_logs.tenant_id and t.owner_id = (select auth.uid())));
```

**Important nuance:** the backend connects with the **service-role** connection,
which **bypasses RLS**. On the public API path it therefore enforces tenancy
**in SQL** itself (`where tenant_id = %s`). RLS is the defense-in-depth guarantee;
the service-scoped queries are the day-to-day enforcement.

## Helper — `usage_today(tenant)`
A SQL function that counts a tenant's calls since **midnight UTC**. The rate
limiter calls it to decide `200` vs `429`.

```sql
-- supabase/migrations/0001_init.sql
create or replace function public.usage_today(tenant uuid)
returns integer language sql stable security invoker set search_path = ''
as $$
    select count(*)::int from public.usage_logs
    where tenant_id = tenant and created_at >= date_trunc('day', now());
$$;
```
It's called from Python in `services/usage.py::usage_today` (`select public.usage_today(%s)`).
