FROM python:3.14-slim

WORKDIR /app

# Build deps + curl for health checks. Postgres client kept for production debugging.
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY seed_data.py .
COPY migrations ./migrations

# Storage volume — bind-mount or volume-mount in prod
RUN mkdir -p /var/storage && chmod 700 /var/storage
ENV STORAGE_ROOT=/var/storage

EXPOSE 8023

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8023/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8023"]
