# Slim Python image for the FastAPI backend.
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (better layer caching).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code.
COPY app ./app

# Cloud Run injects the PORT env var; default to 8080 for local runs.
ENV PORT=8080
EXPOSE 8080

# Shell form so ${PORT} is expanded at runtime. No --reload in production.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
