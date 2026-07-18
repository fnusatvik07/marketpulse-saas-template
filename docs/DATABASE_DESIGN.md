# Database Design (walkthrough for class)

Our SaaS lives on **Supabase Postgres**. Supabase gives us `auth.users` for free
(that's where signed-up users live). We add three tables in the `public` schema.

## The picture
```
auth.users (Supabase)        ← every signed-up person
     │ 1
     │            owns
     ▼ many? no — exactly 1 in our design
public.tenants               ← a customer's "workspace" (billing unit)
     │ 1
     ├──────────────┐
     ▼ many         ▼ many
public.api_keys    public.usage_logs   ← keys they mint, and every API call
```

## Table 1 — `tenants` (the customer)
| column | type | why |
|---|---|---|
| `id` | uuid (PK) | the tenant's id |
| `owner_id` | uuid → `auth.users(id)` | which logged-in user owns it |
| `name` | text | display name ("student1's workspace") |
| `plan` | text = `free` | for future paid tiers |
| `daily_quota` | int = `100` | max API calls/day — protects our upstream cost |
| `created_at` | timestamptz | — |

**Teaching point:** `owner_id` is a **foreign key to `auth.users`**. This is why a fake
user id is rejected — the DB guarantees a tenant always maps to a real person.

## Table 2 — `api_keys` (machine credentials)
| column | type | why |
|---|---|---|
| `id` | uuid (PK) | — |
| `tenant_id` | uuid → `tenants(id)` | which customer the key belongs to |
| `name` | text | user's label ("my-first-key") |
| `key_prefix` | text | first ~12 chars, safe to show in a list |
| `key_hash` | text | **sha256 of the key** — never the raw key |
| `last_used_at` | timestamptz | updated on every call |
| `revoked` | bool = false | soft-delete a key |

**Teaching point:** we store only the **hash**. If the database leaks, the keys are
useless. Even we can't recover a lost key — the customer rolls a new one. Same idea as
password hashing.

## Table 3 — `usage_logs` (metering)
| column | type | why |
|---|---|---|
| `id` | bigint identity (PK) | — |
| `tenant_id` | uuid → `tenants(id)` | who made the call |
| `api_key_id` | uuid → `api_keys(id)` | which key |
| `endpoint` | text | what they hit |
| `status_code` | int | 200 / 429 / … |
| `created_at` | timestamptz | when (indexed with tenant_id) |

One row per API call. This powers rate limiting and the usage dashboard (Level 7).

## Row-Level Security (the multi-tenant guarantee)
We turned **RLS ON** for all three tables. Policies say: *a logged-in user can only touch
rows belonging to their own tenant* (`owner_id = auth.uid()`). This is enforced by the
**database**, not our code — tenant A physically cannot read tenant B's rows.

The backend's public API path uses the **service-role** connection (bypasses RLS) and
enforces tenancy in SQL itself (`WHERE tenant_id = ...`).

## Helper — `usage_today(tenant)`
A SQL function that counts a tenant's calls since midnight UTC. Level 7's rate limiter
calls it to decide 200 vs 429.

## How we applied it
One migration file (`supabase/migrations/0001_init.sql`), applied to the live project.
The full SQL + the paste-ready prompt is in [`../prompts/02_infra_supabase.md`](../prompts/02_infra_supabase.md).

## Gotcha we hit live (worth telling students)
- **Connect via the Session pooler** (`aws-0-<region>.pooler.supabase.com:5432`), not the
  direct `db.<ref>.supabase.co` host. The direct host is IPv6-only and refused connections
  from Cloud Run; the pooler is IPv4 and works everywhere.
