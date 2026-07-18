# MarketPulse Backend

FastAPI service. Level 1 is intentionally just a `/health` endpoint to prove the
CI/CD pipeline to Google Cloud Run.

## Run locally
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080
# -> http://localhost:8080/health
```

## Build the container
```bash
docker build -t marketpulse-api ./  # from backend/
docker run -p 8080:8080 marketpulse-api
```

Deployment is automatic: pushing to `main` triggers `.github/workflows/deploy.yml`.
