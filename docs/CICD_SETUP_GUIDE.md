# Level 1 — Set Up CI/CD to Google Cloud Run (Student Guide)

A step-by-step guide to wire a GitHub repo so that **every `git push` to `main` automatically
builds and deploys to Google Cloud Run**. We do this *before* writing any app — the only code
is a `GET /health` endpoint — so we prove the pipeline works first.

```
git push main ─▶ GitHub Actions ─▶ build image ─▶ Artifact Registry ─▶ deploy Cloud Run ─▶ public URL
```

> **Example values used below** (replace with your own):
> Project ID `mydemo-project-502810` · Region `us-central1` · Repo `app-images` ·
> Cloud Run service `marketpulse-api` · GitHub repo `fnusatvik07/mydemo-app`

---

## Part 0 — What you need first
- A **GitHub** account + a repo (public or private).
- A **Google Cloud** account with a **billing account** (Cloud Run has a free tier, but Google
  still requires billing attached; new accounts get $300 free credit — this demo costs ≈ $0).
- That's it. **No Docker, no Supabase, no OpenAI** for this level.

---

## Part 1 — Create the GitHub repo
Create a new repository on GitHub (e.g. `mydemo-app`). Keep it empty for now — we push code later.

---

## Part 2 — Set up Google Cloud (all in the Console UI)
Everything below is at **https://console.cloud.google.com** with your project selected in the
top bar.

### 2.1 Create the project
- Top bar **project dropdown** → **New Project** → name it → **Create**.
- Note the auto-generated **Project ID** (e.g. `mydemo-project-502810`) — you'll need it.
- Select the project in the dropdown.

### 2.2 Enable billing
- ☰ (top-left menu) → **Billing**.
- **Link a billing account** → choose your billing account → **Set account**.
- Confirm the page shows **Billing is enabled**.
- *Why:* Cloud Run and the APIs won't turn on without billing linked.

### 2.3 Enable the two APIs
- ☰ → **APIs & Services → Library**.
- Search **"Cloud Run Admin API"** → **Enable**.
- Search **"Artifact Registry API"** → **Enable**.
- *Why:* Cloud Run runs our container; Artifact Registry stores the built image.

### 2.4 Create the image repository (Artifact Registry)
- ☰ → **Artifact Registry → Repositories** → **+ Create Repository**.
- **Name:** `app-images` · **Format:** Docker · **Mode:** Standard · **Region:** `us-central1`.
- **Create**.
- *Why:* every build produces a Docker image; this is where those images live.

### 2.5 Create the deploy service account + roles
- ☰ → **IAM & Admin → Service Accounts** → **+ Create Service Account**.
- **Name:** `gh-deployer` → **Create and Continue**.
- Grant these **3 roles** (add one at a time):
  - **Artifact Registry Writer** — push images
  - **Cloud Run Admin** — deploy/update the service
  - **Service Account User** — act as the Cloud Run runtime identity
- **Continue** → **Done**.
- *Why:* this is the identity GitHub Actions will deploy *as*. Least privilege — only these 3.

### 2.6 Create + download the key
- Service Accounts list → click **gh-deployer** → **Keys** tab.
- **Add Key → Create new key → JSON → Create** → a `.json` key file downloads to `~/Downloads/`.
- ⚠️ **This file is a secret** — it grants deploy access to your project. Keep it off-screen.

---

## Part 3 — Store the secrets in GitHub
The key goes into **GitHub Secrets only** — never in the repo, never in code, never in `.env`.

1. Open the downloaded `.json` key and **copy its entire contents** (`{ ... }`).
2. GitHub repo → **Settings → Secrets and variables → Actions → New repository secret**.
3. Add these **5 secrets**:

| Secret name | Value | Secret? |
|---|---|---|
| `GCP_SA_KEY` | the full contents of the JSON key | 🔑 **yes — the one real secret** |
| `GCP_PROJECT_ID` | e.g. `mydemo-project-502810` | config |
| `GCP_REGION` | `us-central1` | config |
| `GCP_AR_REPO` | `app-images` | config |
| `GCP_SERVICE` | `marketpulse-api` | config |

4. **Delete the local key file** once pasted:
   ```bash
   rm ~/Downloads/*-*.json    # the service-account key you just downloaded
   ```

> **The whole security story (say this to the class):** the key lives in exactly one place —
> GitHub Secrets — is used only during deploy, and the local copy is deleted right after.
> The repo itself contains no credentials.

---

## Part 4 — What happens next (the pipeline files)
With accounts + secrets ready, the repo gets three files (generated with Claude Code):
1. `backend/app/main.py` — a FastAPI app with just `GET /health`.
2. `backend/Dockerfile` — packages it; runs on the `PORT` Cloud Run provides.
3. `.github/workflows/deploy.yml` — on push to `main`: authenticate → build image → push to
   Artifact Registry → deploy to Cloud Run → print the URL.

Reference workflow:
```yaml
name: Deploy to Cloud Run
on:
  push:
    branches: [main]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - id: auth
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}
      - uses: google-github-actions/setup-gcloud@v2
      - name: Configure Docker for Artifact Registry
        run: gcloud auth configure-docker ${{ secrets.GCP_REGION }}-docker.pkg.dev --quiet
      - name: Build & push image
        run: |
          IMAGE="${{ secrets.GCP_REGION }}-docker.pkg.dev/${{ secrets.GCP_PROJECT_ID }}/${{ secrets.GCP_AR_REPO }}/${{ secrets.GCP_SERVICE }}:${{ github.sha }}"
          docker build -t "$IMAGE" ./backend
          docker push "$IMAGE"
          echo "IMAGE=$IMAGE" >> "$GITHUB_ENV"
      - name: Deploy to Cloud Run
        uses: google-github-actions/deploy-cloudrun@v2
        with:
          service: ${{ secrets.GCP_SERVICE }}
          region: ${{ secrets.GCP_REGION }}
          image: ${{ env.IMAGE }}
          flags: --allow-unauthenticated
```

---

## Part 5 — First deploy & the "it syncs!" demo
```bash
git add -A && git commit -m "chore: CI/CD pipeline + health endpoint" && git push -u origin main
```
- Open the repo's **Actions** tab → watch the job run → the last step prints the **Cloud Run URL**.
- Visit `<url>/health` → you should see `{"status":"ok"}`.
- **Now change something:** edit the `/health` message → commit → push → watch it redeploy
  automatically. That's continuous deployment. ✅

---

## Troubleshooting
| Symptom | Fix |
|---|---|
| `403 / permission denied` on deploy | A role from Part 2.5 is missing on the service account |
| `repository not found` when pushing image | Artifact Registry name/region mismatch (Part 2.4) |
| Container won't start / `PORT` error | App must read the `PORT` env var and bind `0.0.0.0` |
| Can't enable APIs | Billing account not linked (Part 2.2) |
| Auth step fails in Actions | `GCP_SA_KEY` must be the **full** JSON, including the `{ }` |
