# Security Policy — InvestigateIQ

## Reporting

Please report security issues privately. Open a GitHub Security Advisory or email the maintainers; do **not** open a public issue. We aim to acknowledge within 72 hours and provide a remediation timeline within 7 days.

## Current security posture

| Control | Status |
|---|---|
| Password hashing | ✅ `bcrypt` via `passlib` |
| Auth tokens | ✅ JWT HS256, 30-minute access tokens. **Refresh-token rotation: planned.** |
| Rate limiting | ✅ `slowapi` middleware + decorators on `/auth/login` (10/min) and `/auth/register` (5/min) |
| Role-based access control | ✅ `require_role()` dependency; admin/editor/investigator/analyst/journalist tiers |
| Tenant isolation | ⚠️ Single-tenant today. `org_id` + PG-RLS planned (ADR-0001) |
| File upload validation | ✅ MIME allowlist + magic-byte sniff + 50 MiB cap + sha256 dedupe |
| File storage | ✅ Content-addressed local disk. AV scanning + S3/Azure: planned |
| Audit trail | ✅ Append-only `audit_logs` written on every upload/view/download/extract/modify/export. Hash-chained tamper-evidence: planned |
| Security headers | ✅ HSTS, X-Frame-Options DENY, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, CSP |
| Self-elevation to admin | ✅ Closed — registration is hard-coded to `journalist`; admin promotion requires admin |
| Encryption at rest (sensitive columns) | ⚠️ Roadmap (pgcrypto for `voice_transcript`, `ocr_text` of `tlp:red` docs) |
| Token storage (browser) | ⚠️ Currently `localStorage`. Production should set `httpOnly; SameSite=Strict; Secure` cookies — see "JWT storage" below |
| HTTPS termination | ⚠️ Operator responsibility — terminate at the reverse proxy (Caddy/nginx/Cloudflare) |
| Secret management | ✅ `SECRET_KEY` validated `>= 32` chars and not in a weak-list at boot; values read from env / `.env` |

## Threat model (summary)

| Threat (STRIDE) | Mitigation today | Gaps |
|---|---|---|
| **Spoofing** — credential stuffing | bcrypt + rate-limited login | Account lockout not implemented |
| **Tampering** — audit log mutation | App-level append-only | DB-level `REVOKE UPDATE/DELETE` not enforced |
| **Repudiation** — actions denied | Audit log captures actor + IP-hash + action | Hash-chained log entries are roadmap |
| **Info disclosure** — IDOR | Ownership check on case GETs for `journalist` role | Cross-case IDOR for higher roles is acceptable today (single-org tenancy); multi-org work tracked in ADR-0001 |
| **DoS** — request flood | `slowapi` 60/min default | No upstream WAF assumed |
| **EoP** — admin self-elevation | Closed by removing `role` from `UserRegister` | – |

## JWT storage

The default frontend persists the JWT in `localStorage`. This is acceptable for **local development** but XSS-vulnerable for production. The recommended production change is:

1. Backend sets a `Set-Cookie: investigateiq=<jwt>; HttpOnly; SameSite=Strict; Secure` on `/auth/login`.
2. Backend authenticates from the cookie (`Cookie` header) in addition to `Authorization: Bearer`.
3. Frontend drops the `axios.defaults.headers.Authorization` injection and the `persist` middleware on the auth store.
4. CORS keeps `allow_credentials=True`; the deployed origin is added to `ALLOWED_ORIGINS`.

Tracked in ADR-0006.

## File upload pipeline

```
client ─►  /documents/upload?case_id=…
          • Content-Type allowlist
          • magic-byte sniff vs declared type
          • streaming sha256 + size accounting
          • 50 MiB hard cap (UploadTooLargeError → HTTP 413)
          • duplicate sha256 in same case returns existing doc (no rewrite)
       ►  LocalDiskStorage  → file://<root>/<case_id>/<sha[:2]>/<sha>
       ►  DB row (ingestion_status="stored")
       ►  AuditService.log_document_access(action="upload", ip_hash=sha256(ip))
```

`POST /documents/{id}/extract-entities` runs entity extraction asynchronously via FastAPI `BackgroundTasks` and updates `ingestion_status` from `"stored"` → `"extracting"` → `"extracted"`.

## Data classification

Cases carry a `classification` in `{public, restricted, confidential, top_secret}`. Documents carry a `tlp_classification` in `{white, green, amber, red}`. The current implementation surfaces these visually and audits access; column-level encryption keyed by `cases.encryption_key_id` for `top_secret` cases is roadmap.

## Default credentials

The `python seed_data.py` script creates four demo accounts with documented passwords. These exist solely to make local development and the screenshot harness reproducible. **Do not run `seed_data.py` against a production database.** Production bootstrap should print a randomly generated admin password once on first run.

## Dependencies & supply chain

- Pinned versions in `requirements.txt` / `package.json`
- Renovate / Dependabot recommended (not configured in this repo)
- No `--no-verify` or `gpg=false` is permitted in CI

## Reporting timeline (per CVE/HackerOne norms)

- Acknowledge in **72h**
- Triage + impact assessment in **7 days**
- Fix scheduled within **30 days** for high severity, **90 days** otherwise
- Public disclosure coordinated with reporter; default embargo **90 days**
