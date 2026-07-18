# 01 — Authentication (humans log in → JWT)

## The concept
There are **two auth planes** in this app (see `docs/BUILD_LOG.md`):

| Plane | Who | Credential | Used for |
|---|---|---|---|
| 1 | Humans | Supabase **JWT** (login) | the dashboard: manage keys, see usage |
| 2 | Machines | **API key** (`mp_live_…`) | the public `/v1/*` API (see `03_api_keys.md`) |

This file is about **Plane 1**: a person logs in on the React frontend, Supabase
issues them a signed **JWT** (JSON Web Token), and our FastAPI backend **verifies**
that token on every request.

## How login works HERE
1. The frontend calls `supabase.auth.signInWithPassword({ email, password })`
   (`frontend/src/components/Login.jsx`).
2. Supabase returns a session containing an `access_token` (the JWT).
3. `frontend/src/api.js::authHeaders()` pulls that token out of the session and
   attaches it to **every** backend call as `Authorization: Bearer <jwt>`.

```js
// frontend/src/api.js
async function authHeaders() {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  return token ? { Authorization: `Bearer ${token}` } : {}
}
```

## What a decoded Supabase JWT payload looks like
A Supabase user access token is signed with an **asymmetric** key. Its header and
payload decode to roughly this:

```json
// header
{ "alg": "ES256", "typ": "JWT", "kid": "a1b2c3d4-…" }

// payload (claims)
{
  "sub":   "6f5a2e1c-9b3d-4a7e-8c21-1f0a4d9e2b77",   // the user's id (auth.users.id)
  "email": "student1@example.com",
  "aud":   "authenticated",
  "role":  "authenticated",
  "exp":   1752873600,
  "iat":   1752870000,
  "iss":   "https://<project-ref>.supabase.co/auth/v1"
}
```

The backend only keeps two of these claims:

```python
# backend/app/security.py :: get_current_user
return {"id": claims["sub"], "email": claims.get("email")}
```

## How the backend VERIFIES it (the key gotcha)
> **Gotcha (teach this!):** Supabase signs user tokens with **asymmetric keys
> (ES256/RS256)**, NOT the legacy HS256 shared secret `SUPABASE_JWT_SECRET`.

So we do **not** verify with the shared secret. We fetch Supabase's **public**
signing keys from the project's JWKS endpoint and verify against those. `security.py`:

```python
# backend/app/security.py
@lru_cache(maxsize=1)
def _jwk_client() -> jwt.PyJWKClient:
    url = f"{settings.supabase_url}/auth/v1/.well-known/jwks.json"
    return jwt.PyJWKClient(url, headers={"apikey": settings.supabase_anon_key})

def verify_jwt(token: str) -> dict:
    signing_key = _jwk_client().get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        signing_key.key,
        algorithms=["ES256", "RS256"],
        audience="authenticated",
    )
```

Verification steps, in order:
1. Read the token's `kid` (key id) from its header.
2. `PyJWKClient` fetches the matching **public** key from `/auth/v1/.well-known/jwks.json` (cached via `@lru_cache`).
3. `jwt.decode(...)` checks the signature (ES256/RS256), the expiry (`exp`), and that `aud == "authenticated"`.
4. On any failure `verify_jwt` raises **401 Invalid token**.

`SUPABASE_JWT_SECRET` still exists in `config.py` (it's a real env var), but it is
**not used to verify user tokens** — that's the whole point of the gotcha.

### The FastAPI dependency
`get_current_user` is what routes depend on to require a logged-in human:

```python
# backend/app/security.py
def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    claims = verify_jwt(authorization.split(" ", 1)[1])
    return {"id": claims["sub"], "email": claims.get("email")}
```

Every dashboard route (`/me`, `/me/tenant`, `/api-keys`, …) depends on this, so an
absent or invalid token → **401** before any business logic runs.

## Sign-up — avoiding "created but can't sign in"
> **Problem:** Supabase requires **email confirmation** by default. A plain
> client-side `signUp()` creates a user who is *unconfirmed* and therefore **cannot
> log in yet** — a confusing dead-end in a class demo.

**Fix:** we create the user through the **service-role admin API** with
`email_confirm=true`, so they can sign in immediately. `routers/auth.py`:

```python
# backend/app/routers/auth.py :: signup  (POST /auth/signup, status 201)
res = requests.post(
    f"{settings.supabase_url}/auth/v1/admin/users",
    headers={
        "apikey": settings.supabase_service_role_key,
        "Authorization": f"Bearer {settings.supabase_service_role_key}",
        "Content-Type": "application/json",
    },
    json={"email": body.email, "password": body.password, "email_confirm": True},
    timeout=20,
)
```

Rules enforced: password must be **≥ 6 characters** (else `400`). On success it
returns `{"status": "created"}`.

### The sign-up flow end to end
`Login.jsx` in signup mode:
```js
await api.signup(email, password)                       // 1. backend admin-create (auto-confirmed)
await supabase.auth.signInWithPassword({ email, password }) // 2. immediately sign in → JWT
```

So: **POST /auth/signup** (service-role, `email_confirm=true`) → **signInWithPassword**
→ Supabase issues an ES256 JWT → the auth listener in `App.jsx` swaps to the dashboard.

## Concrete request example
```http
GET /me/tenant HTTP/1.1
Host: marketpulse-api-...run.app
Authorization: Bearer eyJhbGciOiJFUzI1NiIsImtpZCI6ImExYjJ...   ← the ES256 JWT
```
- Valid token → `200` + the tenant JSON.
- Tampered / expired / HS256 token → `401 {"detail": "Invalid token: ..."}`.
