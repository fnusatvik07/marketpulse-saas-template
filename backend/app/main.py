"""MarketPulse API — Level 1 skeleton.

Deliberately tiny: one /health route. The goal of this level is to prove the
CI/CD pipeline (GitHub Actions -> Google Cloud Run) works before any real
feature exists. Product code arrives in later levels.
"""
import os

from fastapi import FastAPI

app = FastAPI(title="MarketPulse API")


@app.get("/health")
def health():
    """Liveness probe. Cloud Run (and our pipeline demo) hit this."""
    return {"status": "ok", "version": "v2 — live from class"}


if __name__ == "__main__":
    # Local run: `python -m app.main`. Cloud Run injects PORT; default 8080 locally.
    import uvicorn

    port = int(os.environ.get("PORT", 8080))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port)
