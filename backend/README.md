# InvestigateIQ AI — Backend

Async FastAPI service powering case management, evidence ingestion, AI entity extraction, timeline reconstruction, voice transcription, and source-corroboration story-lead generation.

## Stack (what is actually wired)

- **FastAPI 0.115** (async) + **uvicorn**
- **SQLAlchemy 2.0** async + **PostgreSQL** (prod) / **SQLite** (dev default — zero install)
- **Pydantic v2** + **pydantic-settings**
- **slowapi** rate limiting (middleware + per-route decorators)
- **OpenAI v1 async SDK** for entity / relationship / timeline / contradiction analysis (`gpt-4.1-mini-2025-04-14`)
- **DeepInfra Whisper Large v3** for voice transcription
- **reportlab** for the story-lead PDF export
- **bcrypt / python-jose** for password hashing + JWT

> Roadmap (NOT shipped today): Neo4j sync, Elasticsearch index, Celery workers, SecureDrop / Tor ingestion, pgvector embeddings, Alembic migrations, multi-tenant `org_id` + Postgres RLS. See repo-root `ARCHITECTURE.md` for the planned addition points.

## Prerequisites

- Python 3.11+

That's it. Postgres is optional in dev — the default `DATABASE_URL` is SQLite.

## Setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1            # Windows
# source venv/bin/activate              # macOS / Linux
pip install -r requirements.txt
Copy-Item ..\.env.example .env
# Generate a SECRET_KEY:
#   python -c "import secrets; print(secrets.token_hex(32))"
python seed_data.py                    # populates 6 cases, 60+ entities, 35+ docs
uvicorn app.main:app --reload --port 8023
```

## Env vars

| Variable | Required | Default | Notes |
|---|---|---|---|
| `SECRET_KEY` | yes | — | ≥ 32 chars; validated at boot |
| `DATABASE_URL` | no | `sqlite+aiosqlite:///./investigateiq.db` | Switch to `postgresql+asyncpg://…` in prod |
| `STORAGE_ROOT` | no | `./var/storage` | Where evidence blobs land |
| `ALLOWED_ORIGINS` | no | localhost ports | Comma-separated in env |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | 30 | |
| `RATE_LIMIT_PER_MINUTE` | no | 60 | Global slowapi default |
| `OPENAI_API_KEY` | no | empty | If absent, AI endpoints fall back to deterministic mode |
| `OPENAI_MODEL` | no | `gpt-4.1-mini-2025-04-14` | |
| `DEEPINFRA_API_KEY` | no | empty | Whisper transcription provider |
| `WHISPER_MODEL` | no | `openai/whisper-large-v3` | |
| `MOCK_WHISPER` | no | `false` | Tests set this to `true` |
| `AZURE_DI_ENDPOINT` / `AZURE_DI_KEY` | no | empty | Reserved for an external OCR worker |

## Tests

```powershell
pytest -q
```

In-memory SQLite, mocked Whisper. The rate limiter auto-disables when `pytest` is in `sys.modules`.

## API documentation

- Swagger UI: <http://localhost:8023/api/docs>
- ReDoc: <http://localhost:8023/api/redoc>
- Liveness: `GET /health`

43 endpoints across 8 routers: `auth`, `cases`, `documents`, `entities`, `connections`, `timeline`, `analytics`, `source_interviews`.

## Frontend counterpart

The React 18 + Tanstack Query frontend lives in `../frontend` and runs on port **5023**. See `../frontend/README.md`.
