# Changelog

All notable changes to InvestigateIQ are documented in this file.
This project follows [Keep a Changelog](https://keepachangelog.com/) and
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Real **Dashboard** route with KPI strip, live AI activity feed, and top story-lead ranking.
- Deep-linkable **Case Detail** route with tabbed sub-views (`overview`, `entities`, `timeline`, `documents`, `corroborate`) — replaces the previous modal-over-list UX.
- Frontend **design system** in `src/design-system/`: `Badge`, `Button`, `Card`, `Dialog`, `EmptyState`, `Skeleton`, `Stat`, plus `tokens.ts` for status/classification/risk colour maps.
- `@tanstack/react-query` v5 query hooks (`useCases`, `useCase`, `useCaseStats`, `useEntities`, `useDocuments`, `useTimeline`, `useVoiceRecords`).
- Centralized TypeScript types in `src/types/index.ts` — eliminates the prior 5x duplication of `Case`/`Entity`/`Document` interfaces.
- Backend storage service (`services/storage_service.py`) with content-addressed local-disk backend, sha256 streaming, 50 MiB cap, and a `Storage` protocol for swapping in S3/Azure Blob.
- `seed_data.py` — the missing script that the README and QUICKSTART referenced for months. Seeds 4 users, 6 cases, 60+ entities, 100+ connections, 35+ documents, 80+ timeline events, 3 diarized voice transcripts.
- `LICENSE` (MIT), `SECURITY.md` (threat model + reporting process).
- Favicon + OG image (`/favicon.svg`, `/og-image.svg`) for branded link previews.

### Changed

- `is_active` migrated from `String(5)` storing `"true"/"false"` to a proper `Boolean` column.
- `User.role` for self-registration is now hard-coded to `journalist`; admins promote via `PATCH /auth/users/{id}/role`. Closes a P0 privilege-escalation hole.
- `services/entity_linker.py` and `services/timeline_builder.py` migrated from removed `openai.ChatCompletion.create` (v0 SDK) to async `AsyncOpenAI` (v1 SDK) with `response_format={"type":"json_object"}`.
- `slowapi.SlowAPIMiddleware` is now actually wired (it was created but never registered). `@_limiter.limit(...)` applied to login (10/min) and register (5/min).
- `documents.upload` persists bytes via the storage service (previously the bytes were read and discarded).
- `get_db()` no longer auto-commits on yield — every handler owns its transaction.
- `cases.list_cases` filters by ownership for the `journalist` role.
- `AuditService` is wired to every case mutation, document upload/view/download/extract, and PDF export. Previously implemented but never called.
- `Content-Security-Policy` header added; `Authorization`/`Content-Type`/`X-Request-ID` allow-listed in CORS; response exposes `X-Request-ID` and `Content-Disposition`.
- `requirements.txt` synced with reality: added `reportlab`, `python-dotenv`; removed unused `neo4j`, `elasticsearch` (they had no imports anywhere); upgraded FastAPI/SQLA/Pydantic/OpenAI/passlib to current pins.
- `frontend/package.json` — corrected `lucide-react` pin from the non-existent `^1.16.0` to current `^0.460.0`; removed unused `date-fns` and `@radix-ui/react-slot`; added `@tanstack/react-query`, `clsx`, `tailwind-merge`, `framer-motion`, `@playwright/test`.
- Tailwind config rebuilt with `brand`/`surface`/`accent`/`success`/`warning`/`danger` token palettes, font-family registration, semantic shadows (`glow`, `glow-lg`, `glow-cyan`, `elevated`), gradient backgrounds, and named keyframes.
- `index.html` — added meta description, OG / Twitter card tags, theme-color, favicon, preconnect for Google Fonts, and a `<noscript>` fallback.

### Removed

- `backend/app/routers/_phase_bc_endpoints.py` — its `/voice-records` route is now declared directly inside `cases.py` instead of being attached by import-side-effect.
- Top-level `/documents`, `/entities`, `/timeline`, `/analytics` routes that rendered without a case context — replaced by `/cases/:id/{tab}`.
- Old `frontend/src/components/EmptyState.tsx`, `frontend/src/components/SkeletonCard.tsx` — superseded by `design-system/EmptyState.tsx` and `design-system/Skeleton.tsx`.
- 7 duplicate screenshots (mostly the `@case_*.id.png` redirects to the cases list) — see PART 1 of the audit report.

### Security

- Removed the ability to self-register as `admin`.
- Wired the rate limiter that was previously dead code.
- Added CSP, audit-log writes on every document mutation.

## [1.0.0] — 2025-05-17

### Added

- Initial release. JWT auth, case management, evidence ingestion, AI entity extraction, timeline reconstruction, custom D3 entity graph.
