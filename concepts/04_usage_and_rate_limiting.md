# 04 — Usage metering & rate limiting

## The concept
Every call to the public `/v1/*` API costs **us** money — our upstream
OpenAI/Oxylabs credits. So we **meter every call** (one `usage_logs` row per call)
and **block** a tenant once they've spent their **daily quota**. "Paid vs free" is
just a bigger quota.

## Every /v1 call is logged
The guard `enforce_rate_limit` runs on every `/v1/*` route (after `require_api_key`).
It logs the attempt **whether it succeeds or is blocked**:

```python
# backend/app/security.py :: enforce_rate_limit
tenant_id, key_id = auth["tenant_id"], auth["key_id"]
with db.pool.connection() as conn:
    used = usage_svc.usage_today(conn, tenant_id)   # calls since midnight UTC
    tenant = tenant_svc.get_by_id(conn, tenant_id)
    quota = tenant["daily_quota"]
    allowed = used < quota
    # Log the attempt either way (success AND the blocked 429), tagged with the key.
    usage_svc.log_usage(conn, tenant_id, request.url.path, 200 if allowed else 429, key_id)
if not allowed:
    raise HTTPException(
        status_code=429,
        detail=f"Daily limit reached ({quota}/day on the {tenant['plan']} plan). "
        f"Upgrade your plan to continue.",
    )
return tenant_id
```

Key details:
- **`used < quota`** is the whole rule. `usage_today` calls the SQL helper
  `public.usage_today(tenant)` (counts logs since `date_trunc('day', now())`, i.e. midnight UTC).
- The **blocked** request is *also* logged, with `status_code = 429`. So the logs
  are a true record of every attempt, not just successes.
- Rate limiting is **per tenant** (shared across all that tenant's keys), even
  though each log row is tagged with the specific `api_key_id`.

## The quotas
`services/tenants.py` is the single source of truth:
```python
PLAN_QUOTAS = {"free": 5, "pro": 1000}
```
Free = **5 requests/day** (deliberately tiny so the limit is easy to demo in class,
set by `0002_free_quota_5.sql`). Pro = **1000/day**.

## Example: a Free tenant's 6 calls in one day
`daily_quota = 5`, `plan = free`. Fire six `/v1/extract` calls:

| call | `usage_today` (before) | `used < 5`? | logged status | HTTP result |
|---|---|---|---|---|
| 1 | 0 | yes | 200 | 200 OK |
| 2 | 1 | yes | 200 | 200 OK |
| 3 | 2 | yes | 200 | 200 OK |
| 4 | 3 | yes | 200 | 200 OK |
| 5 | 4 | yes | 200 | 200 OK |
| 6 | 5 | **no** | **429** | **429 Too Many Requests** |

Resulting `usage_logs` (all six rows exist — the 6th is the block):
```
id | endpoint    | status_code | created_at
 1 | /v1/extract | 200         | 2026-07-18 10:00:11+00
 2 | /v1/extract | 200         | 2026-07-18 10:01:02+00
 3 | /v1/extract | 200         | 2026-07-18 10:02:47+00
 4 | /v1/extract | 200         | 2026-07-18 10:03:20+00
 5 | /v1/extract | 200         | 2026-07-18 10:04:05+00
 6 | /v1/extract | 429         | 2026-07-18 10:04:58+00   ← blocked, still logged
```

## The 429 response body
The 6th call returns:
```json
HTTP/1.1 429 Too Many Requests
{
  "detail": "Daily limit reached (5/day on the free plan). Upgrade your plan to continue."
}
```

## Where the dashboard reads usage
- `GET /me/usage` (`routers/tenants.py`) → `{"used": 5, "limit": 5, "plan": "free"}`
  (model `UsageOut`). Drives the usage bar on the Overview page.
- `GET /me/usage/series` → per-day counts for the **last 14 days**
  (`services/usage.py::usage_series`), drives the bar chart.
- The Playground page shows a live `used / limit today · plan` pill and re-fetches
  after every run so you can "watch the quota tick down" (`Playground.jsx`).

## Why this matters (the economics)
The platform's OpenAI/Oxylabs keys are **ours**; every customer call spends *our*
upstream credits. `daily_quota` (set by `plan`) caps that spend. Fixing the 429 is
literally a one-value flip of `plan` → see `07_billing_upgrade.md`.
