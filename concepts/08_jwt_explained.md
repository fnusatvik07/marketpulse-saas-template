# JWT, explained (with a worked example)

A **JWT** (JSON Web Token) is how a user proves "I am logged in" on every request without the
server storing a session or re-checking the password each time. In this app, **Supabase issues
the JWT at login** and **our FastAPI backend verifies it** on every dashboard call.

## 1. What a JWT actually is

A single string with **three parts separated by dots**: `header.payload.signature`.
Each part is **Base64URL-encoded** (not encrypted — just encoded, so anyone can read it; the
*signature* is what makes it trustworthy).

```
eyJhbGciOiJFUzI1NiIsImtpZCI6ImRlNDAwMWNlIiwidHlwIjoiSldUIn0   ← header
.eyJzdWIiOiI2ZWIzZjEwZC1iNDdlLTQyM2UtYjI5Ni1hMzBjYmRjZTM3YWIiLCJlbWFpbCI6InN0dWRlbnQxQGV4YW1wbGUuY29tIiwiYXVkIjoiYXV0aGVudGljYXRlZCIsImV4cCI6MjA5OTk0MTUzNX0   ← payload
.MEUCIQDf9k...QDoAD9Y3   ← signature
```

## 2. Decoding the three parts

**Header** — which algorithm signed it, and which key:
```json
{ "alg": "ES256", "kid": "de4001ce-14b3-4292-b72e-5294bfa625a8", "typ": "JWT" }
```

**Payload** — the *claims* (facts about the user). This is the useful part:
```json
{
  "sub":   "6eb3f10d-b47e-423e-b296-a30cbdce37ab",   // the user's id  ← we use this
  "email": "student1@example.com",
  "aud":   "authenticated",                          // audience — we check this
  "role":  "authenticated",
  "exp":   2099941535                                // expiry (unix time) — we check this
}
```

**Signature** — a cryptographic seal over `base64url(header) + "." + base64url(payload)`.
Only Supabase (which holds the **private key**) can produce it; anyone with the matching
**public key** can *verify* it.

## 3. Why it's tamper-proof (the whole point)

If an attacker edits the payload (say, changes `email` or adds `"role": "admin"`), the
signature no longer matches the new content, and verification fails. You **cannot** forge a
valid token without Supabase's private key. So the backend can trust the claims *after*
verifying the signature — no database lookup needed.

Change one character of the payload → `verify_jwt()` raises → **401 Unauthorized**.

## 4. How OUR backend verifies it (`backend/app/security.py`)

Supabase signs user tokens with **asymmetric ES256 keys** and publishes the **public keys**
at a JWKS URL. We fetch those and verify:

```python
# security.py (simplified)
signing_key = jwt.PyJWKClient(
    f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json"
).get_signing_key_from_jwt(token)

claims = jwt.decode(
    token, signing_key.key,
    algorithms=["ES256", "RS256"],
    audience="authenticated",      # must match `aud`
)                                  # also checks `exp` automatically
user_id = claims["sub"]            # → resolve this user's tenant
```

> ⚠️ **Gotcha we hit live:** modern Supabase uses **ES256** (asymmetric, JWKS). The old
> `SUPABASE_JWT_SECRET` (HS256, symmetric) does **not** verify these tokens. Verify via JWKS.

## 5. The full round-trip (end to end)

```
1. Browser: supabase.auth.signInWithPassword(email, password)
2. Supabase Auth  →  returns a signed JWT (ES256)
3. Browser stores it; sends on every request:
        GET /me/tenant
        Authorization: Bearer eyJhbGci...QDoAD9Y3
4. Backend verify_jwt():  fetch JWKS  →  check signature + aud + exp   ✅
5. claims["sub"]  →  look up this user's tenant  →  return their data
```

## 6. Try it yourself

```bash
# get a real token
TOKEN=$(curl -s "$SUPABASE_URL/auth/v1/token?grant_type=password" \
  -H "apikey: $SUPABASE_ANON_KEY" -H "Content-Type: application/json" \
  -d '{"email":"student1@example.com","password":"Password123!"}' | jq -r .access_token)

# decode the payload (middle part) — no key needed, it's just Base64URL
echo "$TOKEN" | cut -d. -f2 | base64 -d 2>/dev/null | jq

# use it — the backend verifies the signature, then returns YOUR tenant
curl -s https://marketpulse-api-ksfsz3ypwa-uc.a.run.app/me/tenant \
  -H "Authorization: Bearer $TOKEN" | jq
```

## The one line for class
> "A JWT is a **tamper-proof ID card**: Supabase signs it at login, our backend checks the
> signature with Supabase's public key on every request — so we trust *who you are* without
> ever seeing your password or hitting a session store."

See also: [`01_authentication.md`](01_authentication.md) · diagram [`../diagrams/02_authentication_flow.drawio`](../diagrams/02_authentication_flow.drawio).
