# 03 — API keys (machine authentication)

## The concept
The dashboard is for **humans** (JWT auth, `01_authentication.md`). The public
`/v1/*` API is for **machines** — a customer's own backend calling ours. Machines
can't log in with an email/password, so they authenticate with an **API key**.

The security model (say this to the class, from `services/api_keys.py`):
- We generate a random key like `mp_live_…` and show it to the user **once**.
- We store only its **sha256 hash** + a short **prefix**. If the DB leaks, the keys
  are useless. Even we can't recover a lost key — the user rolls a new one.

## Generation — `create_key`
```python
# backend/app/services/api_keys.py :: create_key
raw = "mp_live_" + secrets.token_urlsafe(24)   # the real key, shown once
prefix = raw[:12]                               # e.g. "mp_live_Qx9"
# INSERT (tenant_id, name, key_prefix, key_hash=sha256(raw))
row["key"] = raw                                # attached to the response ONCE
```
- `secrets.token_urlsafe(24)` → a cryptographically random, URL-safe string.
- `_hash(raw)` = `hashlib.sha256(raw.encode()).hexdigest()` (64 hex chars).
- The raw key is **never written to the DB** — only `key_prefix` and `key_hash`.

Route: `POST /api-keys` (`routers/api_keys.py`), JWT-protected via
`get_current_tenant`, returns **201**.

## What create returns vs what list returns (the key difference)
**`POST /api-keys` (create)** — the ONLY time you ever see the raw key:
```json
{
  "id": "a7c1f2d4-3e5b-4c8a-9f01-2b3c4d5e6f70",
  "name": "production",
  "key_prefix": "mp_live_Qx9",
  "last_used_at": null,
  "revoked": false,
  "created_at": "2026-07-18T09:20:03Z",
  "used_today": 0,
  "key": "mp_live_Qx9aB7cD2eF4gH6jK8mN0pQ2rS4tU6vW"   ← raw key, THIS RESPONSE ONLY
}
```
(model `ApiKeyCreated` in `models.py` = `ApiKeyOut` **plus** the `key` field.)

**`GET /api-keys` (list)** — the raw `key` is gone forever; only the prefix remains:
```json
[
  {
    "id": "a7c1f2d4-3e5b-4c8a-9f01-2b3c4d5e6f70",
    "name": "production",
    "key_prefix": "mp_live_Qx9",
    "last_used_at": "2026-07-18T10:05:41Z",
    "revoked": false,
    "created_at": "2026-07-18T09:20:03Z",
    "used_today": 3
  }
]
```
The frontend (`ApiKeys.jsx`) shows the raw key exactly once in a "Copy your key
now — you won't see it again" reveal card, then only ever the `mp_live_Qx9…` prefix.

## How a machine sends the key
`require_api_key` accepts the key **two ways** (`security.py`):
```python
# X-API-Key header  OR  Authorization: Bearer mp_live_...
raw = x_api_key
if not raw and authorization and authorization.lower().startswith("bearer "):
    raw = authorization.split(" ", 1)[1]
```
Example call:
```bash
curl -H "X-API-Key: mp_live_Qx9aB7cD2eF4gH6jK8mN0pQ2rS4tU6vW" \
     https://marketpulse-api-...run.app/v1/whoami
```

## verify_key flow
```python
# backend/app/services/api_keys.py :: verify_key
# One statement: match on the HASH, require not-revoked, stamp last_used_at, return ids.
"update public.api_keys set last_used_at = now() "
"where key_hash = %s and revoked = false returning tenant_id, id"
```
1. Incoming raw key → `sha256` → look up `key_hash`.
2. Row must exist **and** `revoked = false`.
3. Same statement stamps `last_used_at = now()`.
4. Returns `{"tenant_id": ..., "key_id": ...}`; `require_api_key` hands the
   `tenant_id` (and key id) downstream. No match → **401 "Invalid or revoked API key"**.

We never store or compare the raw key — we compare **hashes**, so a stolen DB dump
can't be used to call the API.

## Revocation
`DELETE /api-keys/{key_id}` → `revoke_key` sets `revoked = true`
(soft-delete, scoped to the caller's tenant). Any future `verify_key` for that key
fails immediately because of the `revoked = false` clause.

## Per-key usage tracking
Every metered call logs a `usage_logs` row **tagged with the key**
(`usage_logs.api_key_id`, set in `enforce_rate_limit` → `log_usage`). The list
endpoint joins today's logs back per key to compute `used_today`:
```sql
-- services/api_keys.py :: list_keys
left join (
    select api_key_id, count(*) n from public.usage_logs
    where tenant_id = %s and created_at >= date_trunc('day', now())
    group by api_key_id
) u on u.api_key_id = k.id
```
So the dashboard can show **per-key** call counts for today, not just a tenant total.
(Rate limiting itself is per-**tenant** — see `04_usage_and_rate_limiting.md`.)
