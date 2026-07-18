# 06 — LangSmith (LLM tracing) — OPTIONAL

**What it's for:** LangSmith records a **trace** of every AI/agent run — the prompts, tool
calls, and responses — so you can debug and inspect what the LLM actually did. It is
**optional**: the app runs fine without it. Tracing only turns on when
`LANGSMITH_API_KEY` is set (see `backend/app/config.py`).

> The `lsv2_...` values below are fake placeholders.

---

## Step 1 — Create an account

1. Go to **https://smith.langchain.com** → **Sign up** / **Log in** (GitHub/Google works).
2. Accept any workspace/org setup prompts (the free tier is enough for learning).

---

## Step 2 — Create an API key

1. Click **Settings** (gear, bottom-left) → **API Keys** (or go to
   **https://smith.langchain.com/settings** → **API Keys**).
2. Click **Create API Key** → choose **Personal Access Token** (or Service key) → name it
   `marketpulse` → **Create**.
3. **Copy the key now** — it looks like `lsv2_pt_AbCdEf...` and is shown only once.

| Copy this value | → `.env` var | → GitHub secret |
|---|---|---|
| the API key (`lsv2_...`) | `LANGSMITH_API_KEY` | `LANGSMITH_API_KEY` |

---

## Step 3 — Set the three companion settings

These don't come from a console — you just set them. Defaults are already in
`backend/app/config.py`, but set them explicitly so behavior is obvious:

| Var / secret | Value | Meaning |
|---|---|---|
| `LANGSMITH_TRACING` | `true` | turn tracing on (`false` = off) |
| `LANGSMITH_ENDPOINT` | `https://api.smith.langchain.com` | LangSmith API URL (use `https://eu.api.smith.langchain.com` if your account is in the EU region) |
| `LANGSMITH_PROJECT` | `marketpulse` | the project name traces are grouped under (you'll see it in the dashboard; it's auto-created on first trace) |

Each maps to a `.env` var **and** a GitHub secret of the same name.

> **Note:** the code also mirrors these to the legacy `LANGCHAIN_*` names automatically, so
> you only ever set the `LANGSMITH_*` ones.

---

## Step 4 — Where they go

- **Local dev:** in the root `.env`:
  ```
  LANGSMITH_TRACING=true
  LANGSMITH_ENDPOINT=https://api.smith.langchain.com
  LANGSMITH_API_KEY=lsv2_pt_YOURKEY
  LANGSMITH_PROJECT=marketpulse
  ```
- **Production:** add all four as GitHub Actions secrets (see `05_github_secrets.md`).

To **disable** tracing later, set `LANGSMITH_TRACING=false` or leave `LANGSMITH_API_KEY`
empty.

---

## Step 5 — How to view traces

1. Trigger an AI/agent action in the app (e.g. run an analysis).
2. Go to **https://smith.langchain.com** → **Projects** (or **Tracing Projects**) in the
   left sidebar.
3. Click the **`marketpulse`** project → you'll see a list of runs. Click one to expand the
   full tree: system/user prompts, each tool call, tokens, latency, and the final output.

---

## ✅ Verify it works

- **Key check** (replace placeholders):
  ```bash
  curl https://api.smith.langchain.com/info \
    -H "x-api-key: lsv2_pt_YOURKEY"
  ```
  A JSON response with version info = the key is accepted. `401`/`403` = bad key or wrong
  region endpoint (try the EU endpoint).
- **End-to-end:** after running an AI action with `LANGSMITH_TRACING=true`, a **new run
  appears within seconds** in the `marketpulse` project. No new run = check that the API key
  is set and tracing is `true` (the app only enables tracing when the key is present).
