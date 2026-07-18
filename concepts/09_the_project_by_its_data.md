# The whole project, explained through its data

The fastest way to understand this SaaS is to watch the database. Every action a user takes
writes a row. Below are **real rows from the live database**, plus the exact permission rules.

---

## The 4 tables (and how a user flows through them)

```
register  →  a row in auth.users            (Supabase Auth)
first login → a row in public.tenants        (their workspace + plan + quota)
create key  → a row in public.api_keys       (hash only)
call /v1/*  → a row in public.usage_logs      (metering)
upgrade     → the SAME tenants row is edited  (plan + daily_quota change)
```

---

## 1. `tenants` — one workspace per user  (real rows)

| owner_email | name | plan | daily_quota | tenant_id |
|---|---|---|---|---|
| student1@example.com | student1's workspace | `free` | 5 | ed97c7f1… |
| classdemo@example.com | classdemo's workspace | `free` | 5 | cc3e503e… |
| admin@marketpulse.app | admin's workspace | `free` | 5 | 733e5169… |

Note: the **admin is just another tenant** — being admin is about the *email*, not the row.

## 2. `api_keys` — machine credentials  (real rows, hash truncated)

| name | key_prefix (shown in UI) | key_hash (sha256, stored) | revoked |
|---|---|---|---|
| dashboard-demo | `mp_live___yr` | `2de10e76142d…` | false |
| live-demo-key  | `mp_live_Wgle` | `1f9c1f78af2d…` | false |
| my-first-key   | `mp_live__1kh` | `4280ea949f64…` | false |

The **raw key is never stored** — only its sha256 hash. On a call, the backend hashes the
incoming key and looks up this column. Losing a key = roll a new one.

## 3. `usage_logs` — one row per API call  (example rows)

| tenant_id | api_key_id | endpoint | status_code | created_at |
|---|---|---|---|---|
| ed97c7f1… | 8f… (dashboard-demo) | `/v1/extract` | `200` | 12:29:44 |
| ed97c7f1… | 8f… | `/v1/extract` | `200` | 12:31:02 |
| ed97c7f1… | 8f… | `/v1/whoami`  | `429` | 12:33:10 ← quota hit |

The rate limiter counts these: `select public.usage_today(tenant)` vs `daily_quota`.

---

## 4. Permission rules — the actual RLS policies (from `pg_policies`)

Row-Level Security is **ON** for all three tables. These policies exist in the live DB:

| table | policy | command | rule |
|---|---|---|---|
| `tenants` | tenants_select / insert / update / delete | SELECT/INSERT/UPDATE/DELETE | `owner_id = auth.uid()` — you only see/edit **your** tenant |
| `api_keys` | api_keys_all | ALL | key's tenant must be owned by `auth.uid()` |
| `usage_logs` | usage_logs_select | SELECT | log's tenant must be owned by `auth.uid()` |

**What this means:** when the dashboard queries with a user's JWT (anon key), Postgres itself
filters rows to that user. Tenant A **cannot** read tenant B — enforced by the database, not
by app code.

**Two access modes:**
- **Dashboard (customer):** anon key + user JWT → **RLS applies** → scoped to their tenant.
- **Public API + admin:** the backend uses the **service-role** connection → **RLS bypassed**
  → the code enforces tenancy (`WHERE tenant_id = …`) or, for admin, deliberately reads all.

---

## 5. Customer vs Admin — same data, different lens

**`GET /me` for a customer:**
```json
{ "email": "student1@example.com", "is_admin": false }
```
**`GET /me` for the admin:**
```json
{ "email": "admin@marketpulse.app", "is_admin": true }
```
`is_admin` is computed as `email ∈ ADMIN_EMAILS`. It unlocks the **Admin** tab and `/admin/*`.

**`GET /admin/tenants` (admin only)** returns every workspace with cross-tenant data:
```json
[
  { "owner_email": "student1@example.com",  "plan": "free", "daily_quota": 5, "used_today": 0, "active_keys": 3 },
  { "owner_email": "classdemo@example.com", "plan": "free", "daily_quota": 5, "used_today": 0, "active_keys": 0 },
  { "owner_email": "admin@marketpulse.app", "plan": "free", "daily_quota": 5, "used_today": 0, "active_keys": 0 }
]
```
A customer calling `/admin/tenants` gets **403 Forbidden** (`get_current_admin`).

---

## 6. "Billing" is one value flipping

Upgrade (customer clicks Pay, or admin upgrades them) → `POST /me/plan` / `/admin/tenants/{id}/plan`:

```
BEFORE:   student1's workspace | plan=free | daily_quota=5
                       ↓  set_plan(tenant, 'pro')
AFTER:    student1's workspace | plan=pro  | daily_quota=1000
```

That single `UPDATE tenants SET plan=…, daily_quota=…` is the entire billing mechanism.
In production a **Stripe webhook** calls the same endpoint instead of a button.

---

## See it live yourself
```sql
-- in the Supabase SQL editor
select u.email, t.plan, t.daily_quota from tenants t join auth.users u on u.id=t.owner_id;
select name, key_prefix, revoked from api_keys;             -- note: no raw key column exists
select policyname, cmd from pg_policies where schemaname='public';
```
