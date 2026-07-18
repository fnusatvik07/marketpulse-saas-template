# Frontend rules (React 18 + Vite)

- **Function components only**, one per file in `src/components/*.jsx`. Keep them small and focused; use hooks (`useState`, `useEffect`) — no class components.
- **All backend calls go through `src/api.js`.** Never call `fetch` to the backend from a component. `api.js` attaches the Supabase JWT (`Authorization: Bearer <token>`) to every request; add a new endpoint as a method on the exported `api` object.
  - The one exception is `runExtract` (also in `api.js`): the public `/v1/extract` call authenticates with an **API key** (`X-API-Key`), not the JWT, so it consumes the tenant's quota like a real customer.
- **Auth via Supabase** — read the session with `supabase.auth.getSession()` / `onAuthStateChange`; the client lives in `src/lib/supabase.js`. Don't instantiate Supabase clients elsewhere.
- **Env via `import.meta.env.VITE_*`** — `VITE_API_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`. Only `VITE_`-prefixed vars reach the browser.
- **No secrets in the bundle.** Only public values (Supabase URL + anon key, API base URL) belong in the frontend — never a service-role key, JWT secret, OpenAI/Oxylabs key. RLS + the backend enforce real security.
- Keep types honest: validate shapes returned by `api.*` before rendering; handle the thrown `Error` (`api.js` throws on non-2xx with `body.detail`).
- Dev server runs on **:3000** (`npm run dev`); it calls the backend on `:8080`.
