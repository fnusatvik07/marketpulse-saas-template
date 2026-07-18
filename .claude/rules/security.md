# Security rules

## Secrets
- **Never commit secrets.** They live only in a git-ignored `.env` (backend, project root) locally, and in **GitHub Secrets → Cloud Run env vars** in production (see `.github/workflows/deploy.yml`).
- `.env`, `.env.*` are git-ignored (except `.env.example`); `*.pem`, `*.key`, and `*-key*.json` / `service-account*.json` too. Keep `.env.example` / `frontend/.env.example` updated (keys only, no values) when a var is added.
- Read secrets through `config.settings` (backend) — never hardcode. In the frontend only public values ship (`VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_URL`); a service-role key, JWT secret, or OpenAI/Oxylabs key must never reach the bundle.

## API keys
- Format `mp_live_<random>`; generate with `secrets.token_urlsafe`. Shown to the user **exactly once** at creation.
- Store **sha256 hash + short prefix** only — never the raw key. Verify by hashing the presented key and matching `key_hash where revoked = false`. Revoke = flip `revoked`, don't delete.

## Human auth (JWT)
- Verify Supabase access tokens against the project **JWKS** endpoint (`/auth/v1/.well-known/jwks.json`), algorithms `ES256`/`RS256`, audience `authenticated`. Cache the JWKS client.
- Admin access is gated by `ADMIN_EMAILS` (comma-separated) via the `get_current_admin` dependency.

## Rate limiting
- The public `/v1` API is metered per tenant per day (`enforce_rate_limit`) and blocks with `429` past the plan quota — this is what caps upstream OpenAI/Oxylabs spend. Log every call (success and blocked) to `usage_logs`.

## Infra
- The GCP service account (GitHub secret `GCP_SA_KEY`) is **least-privilege** — only Artifact Registry push + Cloud Run deploy. Don't broaden it or reuse it for other jobs.
- CORS is currently `*` for the demo — tighten `allow_origins` to the real frontend origin before production.
