# 03 — Oxylabs (web scraping) — OPTIONAL

**What it's for:** Oxylabs is a scraping API the app uses to pull **live** Amazon product
data. It is **optional**: without credentials the app runs in **MOCK mode** using saved
sample data (fixtures), so everything still works with zero cost.

> ### MOCK vs LIVE (important)
> The backend decides the mode automatically (`backend/app/agent/config.py`):
> - **MOCK mode** — used when `OXYLABS_USERNAME` **or** `OXYLABS_PASSWORD` is missing.
>   The agent returns pre-saved fixture data. No account, no credits needed. Great for
>   learning and demos.
> - **LIVE mode** — used when **both** username and password are present. The agent makes
>   real Oxylabs scraping calls (costs credits).
> - You can also force mock even with creds set: `OXYLABS_MOCK=true`.
>
> **If you just want the app to work, skip this file entirely** — leave both vars blank.

---

## Step 1 — Sign up / start a trial (only if you want LIVE mode)

1. Go to **https://oxylabs.io**.
2. Choose a scraper product — for Amazon use **Web Scraper API** (formerly "Realtime
   Crawler" / "E-Commerce Scraper API"). Click **Start free trial** / **Try for free**.
3. Create an account and complete any verification. Oxylabs usually offers a limited
   **free trial** with some credits — enough to test LIVE mode.

---

## Step 2 — Get the API username & password

1. Log in to the **Oxylabs dashboard** (**https://dashboard.oxylabs.io**).
2. Open your **Web Scraper API** product → find the **API user credentials**
   (sometimes under **"Users"** or **"API Access"**).
3. Create/note the **sub-user username** and its **password**. These are the **API
   credentials**, *not* your account login email — though for some plans they match.

| Copy this value | → `.env` var | → GitHub secret |
|---|---|---|
| API username | `OXYLABS_USERNAME` | `OXYLABS_USERNAME` |
| API password | `OXYLABS_PASSWORD` | `OXYLABS_PASSWORD` |

The app calls the endpoint `https://realtime.oxylabs.io/v1/queries` (hardcoded — you do
not configure it).

---

## Step 3 — Where it goes

- **Local dev:** put both in the root `.env`. Leave blank to stay in MOCK mode.
- **Production:** add both as GitHub Actions secrets (see `05_github_secrets.md`). If you
  leave the secrets empty, Cloud Run runs in MOCK mode — which is fine.

---

## ✅ Verify it works

- **Check the credentials directly** (LIVE only — replace placeholders):
  ```bash
  curl 'https://realtime.oxylabs.io/v1/queries' \
    -u 'YOUR_OXYLABS_USER:YOUR_OXYLABS_PASS' \
    -H 'Content-Type: application/json' \
    -d '{"source":"amazon_search","query":"headphones","domain":"in"}'
  ```
  A JSON result with scraped data = LIVE creds work. `401 Unauthorized` = wrong creds.

- **Check which mode the app is in:** run a scrape from the app.
  - If you set both vars → results should reflect real, current Amazon data (LIVE).
  - If you left them blank → results come from the fixtures (MOCK) and look identical every
    time. Both are "working" — MOCK is expected when no creds are set.
