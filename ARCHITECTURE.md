# Architecture — InvestigateIQ

## Overview

InvestigateIQ is a single-tenant (today) investigative intelligence application with three runtime planes:

1. **React SPA** — Vite + TypeScript + Tailwind, code-split per route, react-query for server state.
2. **FastAPI backend** — Async SQLAlchemy 2.0 over SQLite (dev) or PostgreSQL (prod), eight resource routers plus a `meta` router for `/health` and `/`.
3. **AI services** — async OpenAI v1 SDK for entity/relationship/timeline analysis; DeepInfra Whisper Large v3 for voice; mocking fallbacks for offline demos.

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Browser (5023)                             │
│  React 18 + TS · Tanstack Query · Tailwind DS · Framer · Lucide     │
│  Routes:  /login   /dashboard   /cases   /cases/:id/{tab}           │
└──────────────────────────┬──────────────────────────────────────────┘
                           │  HTTPS · Bearer JWT · X-Request-ID
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       FastAPI (8023)                                │
│  Middleware:  CSP · HSTS · XFO · X-Request-ID · slowapi             │
│  Routers   :  auth · cases · documents · entities · connections     │
│               timeline · analytics · source_interviews              │
│  Services  :  storage · audit · document_analyzer · entity_linker   │
│               timeline_builder · contradiction_detector · whisper   │
│               source_corroboration · story_lead_report (PDF)        │
└──────────┬───────────────┬───────────────┬──────────────────────────┘
           │               │               │
           ▼               ▼               ▼
   SQLite/Postgres    Local FS           OpenAI v1
   (async SA 2.0)     (content-addr.)    (GPT-4.1-mini)
                                          DeepInfra
                                          (whisper-large-v3)
```

## Request lifecycle

1. **Auth.** Frontend `POST /api/v1/auth/login` exchanges credentials for a JWT (HS256, 30-min default). The token is stored in `localStorage` and attached to every subsequent request as `Authorization: Bearer …`. (Production should set a `httpOnly; SameSite=Strict; Secure` cookie instead — see ADR-0002 and SECURITY.md.)
2. **Routing.** A request hits FastAPI: `slowapi.SlowAPIMiddleware` enforces global rate limits and the `@_limiter.limit(...)` decorators on `/auth/login` and `/auth/register`. The `security_headers_middleware` injects CSP/HSTS/XFO/Permissions-Policy. The `request_id_middleware` stamps `X-Request-ID` and logs a structured line per request.
3. **Authorisation.** Routes that mutate state depend on `require_role(...)`. Today's tenancy model: `admin` / `editor` / `investigator` / `analyst` see all cases; plain `journalist` sees only cases they lead or created. Multi-tenant `org_id` + Postgres RLS is on the roadmap (ADR-0001).
4. **Persistence.** Handlers own their own `await db.commit()`. `get_db()` does *not* auto-commit on yield — that was the previous behaviour and caused implicit writes on GET requests.
5. **AI invocation.** Long-running OpenAI / Whisper calls are dispatched via FastAPI `BackgroundTasks` (cheap path) or directly inside the request when the user explicitly clicks "Run Corroboration". The OpenAI client is the v1 async SDK with `response_format={"type":"json_object"}` to constrain hallucinated structure.
6. **Audit.** Every document upload/view/download/extract, every case creation/modification, and every PDF export writes an `audit_logs` row through `AuditService`. Append-only enforcement at the DB layer is on the roadmap.

## Data model

```
users ─┐                         ┌─ entities ──┐
       │                         │             │ from_/to_entity_id
       └─► investigation_cases ──┼─ documents  │
              │  (1-to-N)        │             │
              │                  ├─ timeline_events
              │                  ├─ entity_connections ◄┘
              │                  ├─ sources
              │                  └─ source_interviews   (Whisper transcripts + diarization)
              │
              └────────── audit_logs (actor_id → users, target_id polymorphic)
```

- Primary keys: `uuid.uuid4`.
- Foreign keys: declared in `V001__init_schema.sql` (PG-targeted). ORM models do not yet declare them — see ADR-0003 for the planned remediation.
- JSON-in-text columns (`tags`, `aliases`, `entity_ids`, `document_ids`, `evidence_docs`, `entities_extracted`) are wrapped by getters/setters; the Pydantic response models parse them into native arrays/dicts before serialisation, so clients always see real JSON arrays/objects.

## Frontend architecture

```
src/
  App.tsx                       # React Router + QueryClientProvider + Layout
  design-system/                # 8 primitives — single source of truth for visuals
    tokens.ts                   # STATUS_COLOR, RISK_COLOR, ENTITY_TYPE_COLOR, …
    Button.tsx Badge.tsx Card.tsx Dialog.tsx EmptyState.tsx
    Skeleton.tsx Stat.tsx
  api/
    client.ts                   # axios + 401 logout + 429/5xx toast
    queries.ts                  # tanstack-query keys + hooks (useCases, useCaseStats, …)
  pages/
    LoginPage.tsx               # gradient + glow + glass card
    DashboardPage.tsx           # hero + KPI strip + live AI activity + story-lead list
    CasesPage.tsx               # grid + filters + create-dialog
    CaseDetailPage.tsx          # KPI strip + tab nav (Outlet)
      case-detail/Overview|Entities|Timeline|Documents|Corroborate Tab.tsx
  store/authStore.ts            # zustand + persist (token + minimal user)
  types/index.ts                # shared TS types
```

Routing decisions:

- `/cases/:caseId/{overview|entities|timeline|documents|corroborate}` is the canonical deep-link pattern. Earlier versions of this app rendered the case detail as a modal over the cases list, which broke browser-back and link-sharing — that pattern is gone. The legacy `/documents`, `/entities`, `/timeline`, `/analytics` top-level routes were removed because they had no case context; case-scoped tabs replaced them.
- Every route except `/login` is wrapped in `<Suspense fallback={…}>` and `lazy(() => import(...))` so the initial bundle does not pay for the d3 / recharts cost on first paint.

## AI pipeline

| Stage | Service | Notes |
|---|---|---|
| OCR text → entities | `services/document_analyzer.py` | OpenAI chat completion with JSON-mode; falls back to `{}` on failure with `error` field. |
| Entities → typed relationships | `services/entity_linker.py` | v1 async SDK; previously called removed v0 `ChatCompletion.create` — fixed. |
| Documents → timeline events | `services/timeline_builder.py` | Same. |
| Timeline gap detection | `services/timeline_builder.py:flag_timeline_gaps` | Returns gap_period + significance. |
| Contradiction detection | `services/contradiction_detector.py` | Cross-document text-vs-text inconsistencies. |
| Voice → diarized transcript | `services/whisper_service.py` | DeepInfra `openai/whisper-large-v3` over OpenAI-compatible REST. |
| Transcript ↔ document corroboration | `services/source_corroboration_analyzer.py` | Hybrid: deterministic substring + GPT-assisted ranking. |
| Story-lead PDF | `services/story_lead_report_service.py` | `reportlab` PDF. Headers expose `X-InvestigateIQ-Leads` + `X-InvestigateIQ-Mode`. |

## Storage architecture

`services/storage_service.py` declares a `Storage` protocol with `write_stream / open / exists`. The default `LocalDiskStorage` keys uploads by `case_id/sha256[:2]/sha256`, providing content-addressed dedupe and predictable path layout. The same protocol is intended to be implemented for S3 (`boto3`) or Azure Blob in production; wiring is a one-file change behind `get_storage()`.

## Security architecture

See `SECURITY.md` for the full threat model and ADR-0004 for the planned PG-RLS tenancy story.

## Operations

`/health` returns `{status, app, version}` for liveness probes. The middleware logs one line per request including method, path, status, duration, request-id. Application-level metrics (Prometheus, OpenTelemetry tracing) are listed in ADR-0005 — not yet wired.
