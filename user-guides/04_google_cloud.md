# 04 — Google Cloud (Cloud Run deploy credentials)

**What it's for:** GitHub Actions builds the app's Docker images and deploys them to
**Google Cloud Run**. To let it do that automatically, you create a **service account**
(a robot identity), give it three roles, and download its **JSON key** — which becomes the
GitHub secret `GCP_SA_KEY`. You also record four config values (project, region, repo,
service name).

> This aligns with `docs/CICD_SETUP_GUIDE.md` (Level 1). If you already did that guide,
> you have all of this — this file is the consolidated credential reference.
>
> **Example values used below (replace with your own):**
> Project ID `mydemo-project-502810` · Region `us-central1` · Repo `app-images` ·
> Service `marketpulse-api`.

Everything can be done **two ways**: the **Console UI** or the **gcloud CLI**. Pick one.

---

## The 5 values you will end up with

| → GitHub secret | Example | What it is |
|---|---|---|
| `GCP_SA_KEY` | `{ "type": "service_account", ... }` | full JSON key file contents (**the real secret**) |
| `GCP_PROJECT_ID` | `mydemo-project-502810` | your project's ID |
| `GCP_REGION` | `us-central1` | region for Artifact Registry + Cloud Run |
| `GCP_AR_REPO` | `app-images` | Artifact Registry repository name |
| `GCP_SERVICE` | `marketpulse-api` | Cloud Run service name (backend) |

> These map to `.github/workflows/deploy.yml` variables `secrets.GCP_*`. They are **not**
> in `.env` — they are deploy-time GitHub secrets only. (The frontend service name
> `marketpulse-web` is hardcoded in the workflow, so it needs no secret.)

---

## OPTION A — Console UI

### A1. Create the project
- **https://console.cloud.google.com** → top-bar **project dropdown** → **New Project** →
  name it → **Create**.
- Copy the auto-generated **Project ID** → this is `GCP_PROJECT_ID`.
- Select the project in the dropdown.

### A2. Enable billing
- ☰ (top-left) → **Billing** → **Link a billing account** → choose account → **Set account**.
- Confirm it says **Billing is enabled**. (New accounts get $300 free credit; this demo ≈ $0.)

### A3. Enable the two APIs
- ☰ → **APIs & Services → Library**.
- Search **"Cloud Run Admin API"** → **Enable**.
- Search **"Artifact Registry API"** → **Enable**.

### A4. Create the Artifact Registry Docker repo
- ☰ → **Artifact Registry → Repositories** → **+ Create Repository**.
- **Name:** `app-images` (→ `GCP_AR_REPO`) · **Format:** Docker · **Mode:** Standard ·
  **Region:** `us-central1` (→ `GCP_REGION`).
- **Create**.

### A5. Create the service account + 3 roles
- ☰ → **IAM & Admin → Service Accounts** → **+ Create Service Account**.
- **Name:** `gh-deployer` → **Create and Continue**.
- Grant these **3 roles** (add one at a time):
  - **Artifact Registry Writer** — push images
  - **Cloud Run Admin** — deploy/update the service
  - **Service Account User** — act as the Cloud Run runtime identity
- **Continue → Done**.

### A6. Download the JSON key → `GCP_SA_KEY`
- Service Accounts list → click **gh-deployer** → **Keys** tab.
- **Add Key → Create new key → JSON → Create** → a `.json` file downloads to `~/Downloads/`.
- Open it, **copy the entire `{ ... }` contents** → this is the GitHub secret `GCP_SA_KEY`.
- ⚠️ This file grants deploy access. After pasting into GitHub, **delete it**:
  ```bash
  rm ~/Downloads/*-*.json
  ```

---

## OPTION B — gcloud CLI

Install the CLI first: **https://cloud.google.com/sdk/docs/install**, then `gcloud init`
and `gcloud auth login`.

```bash
# --- variables you choose ---
export PROJECT_ID="mydemo-project-502810"     # must be globally unique
export REGION="us-central1"
export AR_REPO="app-images"
export SERVICE="marketpulse-api"
export SA_NAME="gh-deployer"

# B1. Create the project (or skip if it exists) and select it
gcloud projects create "$PROJECT_ID"
gcloud config set project "$PROJECT_ID"

# B2. Link billing (find your billing account id with: gcloud billing accounts list)
gcloud billing projects link "$PROJECT_ID" --billing-account=XXXXXX-XXXXXX-XXXXXX

# B3. Enable the two APIs
gcloud services enable run.googleapis.com artifactregistry.googleapis.com

# B4. Create the Artifact Registry Docker repo
gcloud artifacts repositories create "$AR_REPO" \
  --repository-format=docker \
  --location="$REGION" \
  --description="App images"

# B5. Create the service account
gcloud iam service-accounts create "$SA_NAME" \
  --display-name="GitHub deployer"

export SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

# B5b. Grant the 3 roles
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${SA_EMAIL}" --role="roles/artifactregistry.writer"
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${SA_EMAIL}" --role="roles/run.admin"
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${SA_EMAIL}" --role="roles/iam.serviceAccountUser"

# B6. Create + download the JSON key
gcloud iam service-accounts keys create ./gh-deployer-key.json \
  --iam-account="$SA_EMAIL"
# -> the contents of gh-deployer-key.json become the GitHub secret GCP_SA_KEY
# After pasting into GitHub, delete it:
#   rm ./gh-deployer-key.json
```

The values map to secrets: `GCP_PROJECT_ID=$PROJECT_ID`, `GCP_REGION=$REGION`,
`GCP_AR_REPO=$AR_REPO`, `GCP_SERVICE=$SERVICE`, `GCP_SA_KEY`=contents of the JSON key.

---

## Where they go

All five are **GitHub Actions secrets only** — never in `.env`, never committed. See
`05_github_secrets.md` for how to add them.

---

## ✅ Verify it works

- **Roles present (CLI):**
  ```bash
  gcloud projects get-iam-policy "$PROJECT_ID" \
    --flatten="bindings[].members" \
    --filter="bindings.members:${SA_EMAIL}" \
    --format="table(bindings.role)"
  ```
  You should see all three: `roles/artifactregistry.writer`, `roles/run.admin`,
  `roles/iam.serviceAccountUser`.

- **Key is valid JSON:**
  ```bash
  cat gh-deployer-key.json | python3 -m json.tool >/dev/null && echo "valid JSON"
  ```

- **End-to-end:** push to `main` and watch the **GitHub → Actions** tab. A green run that
  prints a `*.run.app` URL means `GCP_SA_KEY` + the four config secrets are all correct.
  - `403 permission denied` on deploy → a role from A5/B5b is missing.
  - `repository not found` → `GCP_AR_REPO`/`GCP_REGION` mismatch.
  - Auth step fails → `GCP_SA_KEY` isn't the full JSON (must include the `{ }`).
