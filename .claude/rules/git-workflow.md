# Git workflow rules

- **Conventional Commits**: `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:`, `ci:` …
  Example: `feat(api-keys): return usage_today per key`.
- **The human is the commit author.** Never author or co-author a commit as Claude / an AI —
  no `Co-Authored-By: Claude`, no AI in the author/committer fields. Commit as the human running the repo.
- **Branch off `main`**; open a PR to merge. `main` is the deploy trigger — pushing to it
  builds and ships both Cloud Run services via `.github/workflows/deploy.yml`.
- **Never commit `.env`** (or any real secret). It's git-ignored; keep it that way.
- **Keep `.env.example` in sync** — when you add or rename an env var, add the key (no value)
  to root `.env.example` (backend) and/or `frontend/.env.example`, and to the Cloud Run
  `env_vars` block in `deploy.yml` if the backend needs it at runtime.
- Only commit when asked; don't push unless asked.
