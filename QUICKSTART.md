# Quick start — InvestigateIQ

Five minutes from clone to a populated demo with screenshots.

## Prerequisites

- Python 3.11+
- Node.js 20+
- Git

## 1. Clone

```powershell
git clone <repo-url>
cd project_23_investigateiq_ai
```

## 2. Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1       # PowerShell;  source venv/bin/activate on macOS/Linux
pip install -r requirements.txt

Copy-Item ..\.env.example .env
# Edit .env — set SECRET_KEY to >=32 chars. OPENAI_API_KEY is optional
# (the corroboration falls back to a deterministic mode if absent).

python seed_data.py               # creates investigateiq.db with 6 cases, 60+ entities, 35+ docs
uvicorn app.main:app --reload --port 8023
```

You should see:

```
INFO:     Uvicorn running on http://127.0.0.1:8023 (Press CTRL+C to quit)
Database tables created/verified
```

Test:

```powershell
curl http://localhost:8023/health
# {"status":"ok","app":"InvestigateIQ AI","version":"1.0.0"}
```

## 3. Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5023>.

## 4. Sign in

| Role | Email | Password |
|---|---|---|
| Admin | `admin@investigateiq.test` | `Admin1234567!` |
| Investigator | `lead@investigateiq.test` | `Lead12345678!` |
| Analyst | `analyst@investigateiq.test` | `Analy12345678!` |
| Editor | `editor@investigateiq.test` | `Editor12345678!` |

## 5. Explore

- **Dashboard** — KPI strip, live AI activity, top story leads, case preview grid.
- **Cases → click any card → "AI Corroborate" tab** — runs `POST /api/v1/cases/{id}/corroborate-source` and (optionally) downloads the story-lead PDF.
- **Documents tab** — drag a PDF / image / DOCX in. The upload is stream-hashed (sha256), capped at 50 MiB, and persisted to `backend/var/storage/<case_id>/<sha[:2]>/<sha>`.

## 6. Generate screenshots

```powershell
cd frontend
npx playwright install chromium     # one-time
npm run screenshots                 # writes project-audit/screenshots/*.png
```

The script captures 8 unique screens. It expects the backend to be running with seeded data.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `SECRET_KEY must be at least 32 characters long` at boot | Edit `.env` — generate with `python -c "import secrets; print(secrets.token_hex(32))"` |
| `ModuleNotFoundError: reportlab` | Re-run `pip install -r requirements.txt` after pulling — the deps changed |
| `Failed to fetch http://localhost:8023/...` in browser console | Backend not running, or CORS origin mismatch — check `ALLOWED_ORIGINS` in `.env` |
| Empty Dashboard / Cases page | `python seed_data.py` was not run, or the DB file got deleted — re-run it |
| Frontend won't compile after pulling | Delete `frontend/node_modules` and re-run `npm install` (dependency versions changed) |

## Next steps

- See `DEPLOYMENT.md` for production deployment.
- See `ARCHITECTURE.md` for system design and request lifecycle.
- See `SECURITY.md` for threat model + reporting process.
