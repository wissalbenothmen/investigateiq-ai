# Deployment — InvestigateIQ

## Reference deployment topology

```
  Internet
     │
     ▼
 ┌──────────────────┐
 │ Reverse proxy    │  Cloudflare / Caddy / nginx
 │ (TLS 1.3, WAF)   │  - Forwards X-Forwarded-For
 └─────┬────────┬───┘
       │        │
       ▼        ▼
   /api/*    /*  (static)
       │        │
       ▼        ▼
 ┌──────────┐ ┌──────────────┐
 │ FastAPI  │ │ Vite build   │
 │ uvicorn  │ │ (Caddy/nginx)│
 │ -w 4     │ └──────────────┘
 └─────┬────┘
       │
       ▼
 ┌──────────┐    ┌──────────┐
 │ Postgres │    │ Local FS │  ← swap for S3/Azure Blob via storage_service
 │ 15+      │    │ STORAGE_ │
 └──────────┘    │ ROOT     │
                 └──────────┘
```

## Production checklist (P0)

- [ ] Set `SECRET_KEY` to a unique value ≥ 32 chars (`python -c "import secrets; print(secrets.token_hex(32))"`)
- [ ] Set `DATABASE_URL` to Postgres (`postgresql+asyncpg://…`); SQLite is not for production
- [ ] Set `ALLOWED_ORIGINS` to the production frontend origin only
- [ ] Run with at least 4 uvicorn workers (`gunicorn -w 4 -k uvicorn.workers.UvicornWorker`)
- [ ] Terminate TLS at the reverse proxy with HSTS preload eligible
- [ ] Set up daily DB backups (PG `pg_basebackup` or cloud-managed PITR)
- [ ] Set up off-host evidence backups (rsync `STORAGE_ROOT` or swap to S3 with versioning)
- [ ] Rotate the default seed credentials; better, do not run `seed_data.py` against prod at all
- [ ] Add a health-check probe on `/health` to the load balancer
- [ ] Configure log shipping (the request_id middleware emits one structured line per request)

## Docker compose (dev)

```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: investigateiq
      POSTGRES_USER: investigateiq
      POSTGRES_PASSWORD: investigateiq
    ports: ["5432:5432"]
    volumes: ["pg_data:/var/lib/postgresql/data"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U investigateiq"]
      interval: 10s

  backend:
    build: ./backend
    environment:
      SECRET_KEY: ${SECRET_KEY:?set in shell or .env}
      DATABASE_URL: postgresql+asyncpg://investigateiq:investigateiq@postgres:5432/investigateiq
      OPENAI_API_KEY: ${OPENAI_API_KEY:-}
      ALLOWED_ORIGINS: http://localhost:5023
      STORAGE_ROOT: /var/storage
    depends_on:
      postgres: { condition: service_healthy }
    ports: ["8023:8023"]
    volumes: ["evidence:/var/storage"]
    command: uvicorn app.main:app --host 0.0.0.0 --port 8023

  frontend:
    build: ./frontend
    depends_on: [backend]
    ports: ["5023:5023"]
    environment:
      VITE_API_BASE_URL: http://localhost:8023

volumes:
  pg_data:
  evidence:
```

(`docker-compose.yml` in repo root is the current source of truth; trim it down to this once Neo4j/ES/Redis aren't aspirational.)

## Manual deploy

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY=...
export DATABASE_URL='postgresql+asyncpg://...'
export ALLOWED_ORIGINS='https://yourapp.example.com'
export STORAGE_ROOT=/var/lib/investigateiq/storage
# First boot creates tables. Use Alembic in production once configured (roadmap).
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8023 \
  --access-logfile - --error-logfile -
```

### Frontend

```bash
cd frontend
npm ci
npm run build
# Serve dist/ with Caddy/nginx. SPA fallback: rewrite unknown paths to /index.html.
```

Example Caddyfile:

```Caddyfile
yourapp.example.com {
    encode zstd gzip
    handle /api/* {
        reverse_proxy 127.0.0.1:8023
    }
    handle {
        root * /var/www/investigateiq
        try_files {path} /index.html
        file_server
    }
}
```

## Observability

- `GET /health` returns `{status, app, version}` — wire this to your load balancer's HC.
- Each response carries `X-Request-ID`. Capture it in your reverse-proxy access logs and your client app's bug reports.
- One structured `INFO` log per request: `method=… path=… status=… duration_ms=… request_id=…`. Ship to Loki/Cloudwatch/ELK.
- Application-level metrics (Prometheus) and distributed tracing (OpenTelemetry) are roadmap (ADR-0005).

## Rolling upgrades

1. Run new schema migrations *before* deploying the new code (zero-downtime).
2. Deploy backend behind a rolling-update strategy; the frontend can be deployed independently.
3. Test `/health` and a no-auth `GET /` on the new instances before flipping traffic.
4. Keep one previous release tag deployable as a fast rollback target.

## Backups & retention

- Postgres: nightly base backup + WAL archiving (or your cloud provider's PITR).
- `STORAGE_ROOT`: versioned object storage in production. Local-disk demo only.
- Audit logs: per `SECURITY.md`, append-only; retention ≥ 7 years for legal/journalist shield-law cases.
