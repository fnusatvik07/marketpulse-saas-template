# 05 — Admin vs customer (role-based views)

## The concept
Two kinds of logged-in human hit the **same** dashboard backend:
- **Customer** — sees only **their own** tenant.
- **Admin** (operator) — sees **every** tenant and can change **anyone's** plan.

There are no role columns in the DB. "Admin" is decided entirely by an **allow-list
of emails** in an environment variable.

## How admin is decided — `ADMIN_EMAILS`
```python
# backend/app/config.py
admin_emails: str = ""          # comma-separated, from env / .env / Cloud Run

@property
def admin_email_set(self) -> set[str]:
    return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}
```
Example env: `ADMIN_EMAILS=admin@marketpulse.dev,teacher@example.com`.

The gatekeeper dependency:
```python
# backend/app/security.py :: get_current_admin
def get_current_admin(user: dict = Depends(get_current_user)) -> dict:
    email = (user.get("email") or "").lower()
    if email not in settings.admin_email_set:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
```
The whole `/admin` router is protected by it:
```python
# backend/app/routers/admin.py
router = APIRouter(prefix="/admin", tags=["admin"],
                   dependencies=[Depends(get_current_admin)])
```
So a normal customer hitting any `/admin/*` route gets **403**, verified by the
backend regardless of what the frontend shows.

## `GET /me` drives the UI
```python
# backend/app/routers/tenants.py :: me
return {"email": email, "is_admin": (email or "").lower() in settings.admin_email_set}
```
The frontend uses `is_admin` to decide whether to render the **Admin** nav item:
```js
// frontend/src/components/Sidebar.jsx
if (isAdmin) items.push(['admin', 'Admin'])
```
So the admin console link only appears for allow-listed emails — and even if a
customer forced the route, the `/admin/*` endpoints would still 403.

### Example `/me` responses
**Customer:**
```json
{ "email": "student1@example.com", "is_admin": false }
```
**Admin:**
```json
{ "email": "admin@marketpulse.dev", "is_admin": true }
```

## The exact difference: what each role can see

### Customer — only their own tenant
Customer routes resolve the caller's tenant via `get_current_tenant`, which looks up
the tenant **by `owner_id = the JWT's user id`** (`security.py`). Combined with
RLS (`owner_id = auth.uid()`), a customer can only ever read their **one** tenant,
its keys, and its usage. Endpoints: `/me/tenant`, `/me/usage`, `/api-keys`, …

### Admin — every tenant, via the service role
Admin routes use `services/admin.py`, which runs on the **service-role** DB
connection (bypasses RLS) and **joins `auth.users`** to fetch owner emails —
something a customer's RLS-scoped connection cannot do:
```sql
-- backend/app/services/admin.py :: list_tenants
select t.id, t.name, t.plan, t.daily_quota, t.created_at,
       u.email as owner_email,
       public.usage_today(t.id) as used_today,
       (select count(*) from public.api_keys k
        where k.tenant_id = t.id and not k.revoked) as active_keys
from public.tenants t
join auth.users u on u.id = t.owner_id
order by t.created_at desc
```

### Example `/admin/tenants` row (model `AdminTenant`)
```json
{
  "id": "2b4c8e10-7d3a-4f9b-8a1c-9e0f2d5b6a71",
  "name": "student1's workspace",
  "plan": "free",
  "daily_quota": 5,
  "created_at": "2026-07-18T09:14:22Z",
  "owner_email": "student1@example.com",   ← only admins see owner emails
  "used_today": 5,
  "active_keys": 1
}
```
Rendered as a full customer table in `frontend/src/components/Admin.jsx`
(columns: Owner, Workspace, Plan, Quota, Used today, Keys, Actions).

## Admin can change ANY tenant's plan
```python
# backend/app/routers/admin.py :: set_tenant_plan  (POST /admin/tenants/{tenant_id}/plan)
if body.plan not in tenant_svc.PLAN_QUOTAS:
    raise HTTPException(status_code=400, detail=f"Unknown plan '{body.plan}'")
updated = tenant_svc.set_plan(conn, tenant_id, body.plan)   # any tenant, by id
```
Compare with the **customer** self-serve version `POST /me/plan`, which can only
change the caller's **own** tenant (it never takes a tenant id). Same underlying
`set_plan` — different scope. See `07_billing_upgrade.md`.

## Summary table
| | Customer | Admin |
|---|---|---|
| Decided by | not on the allow-list | email in `ADMIN_EMAILS` |
| `/me.is_admin` | `false` | `true` |
| Sees | only own tenant (RLS + `get_current_tenant`) | all tenants (service-role) |
| Owner emails | no | yes (join `auth.users`) |
| Change plan | own only (`POST /me/plan`) | anyone (`POST /admin/tenants/{id}/plan`) |
| `/admin/*` | **403** | allowed |
