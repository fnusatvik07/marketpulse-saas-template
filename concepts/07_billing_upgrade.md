# 07 — Billing / upgrade ("billing is one value flip")

## The concept
There is **no Stripe, no invoices, no charges** in this app. The entire "billing"
mechanism is: **flip the `plan` column, and its `daily_quota` moves with it.**
Free ⇄ Pro is one row update. That's enough to demonstrate the *mechanism* of a
paid SaaS without any payment integration.

## The single source of truth
```python
# backend/app/services/tenants.py
PLAN_QUOTAS = {"free": 5, "pro": 1000}
```
`free` → 5 requests/day, `pro` → 1000/day. Nothing else distinguishes the plans —
the quota *is* the product tier.

## The one function that does it — `set_plan`
```python
# backend/app/services/tenants.py :: set_plan
def set_plan(conn, tenant_id, plan):
    quota = PLAN_QUOTAS[plan]              # plan → quota, atomically together
    "update public.tenants set plan = %s, daily_quota = %s "
    "where id = %s returning ..."
```
It always sets `plan` **and** `daily_quota` together, so they can never drift apart.

## Two entry points, same function

### 1. Customer self-serve — `POST /me/plan`
```python
# backend/app/routers/tenants.py :: change_plan
if body.plan not in tenant_svc.PLAN_QUOTAS:
    raise HTTPException(status_code=400, detail=f"Unknown plan '{body.plan}'")
return tenant_svc.set_plan(conn, tenant["id"], body.plan)   # caller's OWN tenant
```
This is what the **Upgrade → Pay → Pro** modal calls in `Overview.jsx`. The modal
shows a fake "$49/mo" card form; clicking **Pay** just calls `api.setPlan('pro')` —
its own UI even says *"Demo only — no real charge. Clicking Pay just flips your plan
in the database."* A **Downgrade to Free** link calls `setPlan('free')` to reset the demo.

### 2. Admin override — `POST /admin/tenants/{tenant_id}/plan`
```python
# backend/app/routers/admin.py :: set_tenant_plan
tenant_svc.set_plan(conn, tenant_id, body.plan)   # ANY tenant, by id
```
Same `set_plan`, but for **any** tenant (admin power — see `05_admin_vs_customer.md`).
Used by the **Upgrade → Pro / Downgrade → Free** buttons in the Admin table.

Both validate `plan` against `PLAN_QUOTAS` and reject unknown plans with **400**.

## The tenants row BEFORE and AFTER
A Free tenant that just hit its limit (from `04`):

**BEFORE — `plan = free`:**
```
id          = 2b4c8e10-7d3a-4f9b-8a1c-9e0f2d5b6a71
name        = student1's workspace
plan        = free
daily_quota = 5          ← the 6th call today returned 429
```

Customer clicks **Upgrade → Pay $49** → `POST /me/plan {"plan": "pro"}`:

**AFTER — `plan = pro`:**
```
id          = 2b4c8e10-7d3a-4f9b-8a1c-9e0f2d5b6a71
name        = student1's workspace
plan        = pro
daily_quota = 1000       ← calls work again immediately
```

Run `select plan, daily_quota from tenants;` before and after and you see it plainly:

| moment | plan | daily_quota | next `/v1/extract` |
|---|---|---|---|
| before | free | 5 | **429** (over quota) |
| after | pro | 1000 | **200** (works again) |

**Two columns changed. That is the entire "upgrade."**

## The API response after upgrade
`POST /me/plan` returns the updated tenant (model `Tenant`):
```json
{
  "id": "2b4c8e10-7d3a-4f9b-8a1c-9e0f2d5b6a71",
  "owner_id": "6f5a2e1c-9b3d-4a7e-8c21-1f0a4d9e2b77",
  "name": "student1's workspace",
  "plan": "pro",
  "daily_quota": 1000,
  "created_at": "2026-07-18T09:14:22Z"
}
```
The Overview page re-fetches and the plan badge flips `free` → `pro`, the usage bar
rescales to `/1000`, and the 429s stop.

## How this maps to real production
The economics are real even though the payment isn't: our OpenAI/Oxylabs keys are
the platform's, so `daily_quota` caps our upstream spend. In production you'd put
**Stripe Checkout** in front of the *same* endpoint — a Stripe **webhook** (e.g.
`checkout.session.completed`) would call `set_plan(tenant_id, "pro")` instead of the
demo button. The billing *mechanism* is identical; only the trigger changes from a
button to a verified payment event.
