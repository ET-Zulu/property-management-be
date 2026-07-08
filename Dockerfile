FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
# postgresql-client: needed by alembic entrypoint wait-check
# libpq-dev: needed to compile psycopg2 (not binary) if ever switched
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        postgresql-client \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (better layer caching)
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . /app/

# Cloud Run requires the app to listen on PORT env var (default 8080)
# We read it at runtime so the CMD is flexible
ENV PORT=8080

# Entrypoint: run Alembic migrations then start the server
# alembic upgrade head is idempotent — safe to run on every startup
CMD alembic upgrade head && \
    uvicorn app.main:app \
        --host 0.0.0.0 \
        --port ${PORT} \
        --proxy-headers \
        --forwarded-allow-ips="*"
