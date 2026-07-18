# 02 — OpenAI API key

**What it's for:** the app's AI agent uses an OpenAI model (default `gpt-4o-mini`) to
analyze product/market data. Without this key the AI features cannot run.

> The `sk-...` values below are fake placeholders. A real OpenAI key is shown **once** —
> copy it immediately.

---

## Step 1 — Create an account & add billing

1. Go to **https://platform.openai.com** → **Sign up** / **Log in**.
2. OpenAI API usage is **pay-as-you-go and separate from ChatGPT Plus**. You must add a
   little credit:
   - Click your profile (top-right) → **Settings → Billing** (or **https://platform.openai.com/account/billing**).
   - **Add payment method**, then add a small prepaid credit (e.g. $5) — `gpt-4o-mini`
     is very cheap, so this lasts a long time for learning.

---

## Step 2 — Create the API key

1. Go to **https://platform.openai.com/api-keys** (or profile → **API keys**).
2. Click **+ Create new secret key**.
3. Give it a name (e.g. `marketpulse`), leave default permissions, click **Create secret key**.
4. **Copy the key now** — it looks like `sk-proj-AbCdEf...` and is shown only once.
   If you lose it, delete it and make a new one.

| Copy this value | → `.env` var | → GitHub secret |
|---|---|---|
| the secret key (`sk-proj-...`) | `OPENAI_API_KEY` | `OPENAI_API_KEY` |

> **Optional model override:** the code reads `OPENAI_MODEL` (defaults to `gpt-4o-mini`).
> You normally leave it unset. It is not required as a GitHub secret.

---

## Step 3 — Where it goes

- **Local dev:** put it in the project root `.env` as `OPENAI_API_KEY=sk-proj-...`.
- **Production:** add it as GitHub Actions secret `OPENAI_API_KEY` (see `05_github_secrets.md`).

---

## ✅ Verify it works

Run this from a terminal (replace with your real key):

```bash
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer sk-proj-YOURKEY"
```

- A **JSON list of models** = the key works.
- `401 Incorrect API key provided` = wrong/typo'd key.
- `429 ... insufficient_quota` = the key is valid but you have **no credit** — add billing
  in Step 1.

In the app: once deployed with the key set, trigger an AI analysis — a real result (not an
error) confirms the key and billing are good.
