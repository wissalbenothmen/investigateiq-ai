# InvestigateIQ AI — Frontend

React 18 + TypeScript + Vite + Tailwind 3 SPA. Talks to the FastAPI backend at `http://localhost:8023` (Vite proxies `/api` → `:8023`).

## Stack

| Layer | Library |
|---|---|
| Framework | React 18, TypeScript strict |
| Build | Vite 5 |
| Styling | Tailwind 3 + a real design-system layer (`src/design-system/`) |
| State (client) | Zustand (auth only) |
| State (server) | **@tanstack/react-query v5** |
| HTTP | Axios with 401 / 429 / 5xx interceptors |
| Charts | Recharts |
| Graph | D3 (`d3-force`, `d3-selection`, `d3-zoom`, `d3-drag` — named imports only) |
| Motion | Framer Motion |
| Icons | lucide-react |
| Toast | react-hot-toast |
| Routing | react-router-dom v6 |
| Testing | Vitest + @testing-library/react + Playwright |

## Setup

```powershell
cd frontend
npm install
npm run dev                  # http://localhost:5023
```

## Scripts

| Script | What it does |
|---|---|
| `npm run dev` | Vite dev server on :5023 with HMR + proxy to :8023 |
| `npm run build` | Production build to `dist/` |
| `npm run preview` | Serve the production build locally |
| `npm run typecheck` | `tsc --noEmit` |
| `npm run lint` | ESLint over `src/**/*.{ts,tsx}` |
| `npm run test` | Vitest unit tests |
| `npm run e2e` | Playwright tests |
| `npm run screenshots` | Playwright capture spec — writes `project-audit/screenshots/*.png` |

## Routes

| Path | Purpose |
|---|---|
| `/login` | Glassmorphic gradient login |
| `/dashboard` | Hero, KPI strip, live AI activity feed, top story leads, populated case grid |
| `/cases` | Filterable + searchable case grid |
| `/cases/:caseId` | Case detail shell |
| `/cases/:caseId/overview` | Recent timeline + high-risk entities + latest evidence |
| `/cases/:caseId/entities` | D3 force-directed entity graph + list view |
| `/cases/:caseId/timeline` | Significance-filtered chronological events |
| `/cases/:caseId/documents` | Upload, list, extract entities, TLP-classified |
| `/cases/:caseId/corroborate` | AI source ↔ document corroboration + story-lead PDF |
| `/cases/:caseId/analytics` | Charts (network density, doc coverage, credibility distribution, timeline completeness) |

## Design system

`src/design-system/` is the single source of visual truth. Do not redeclare colour maps inline.

| Primitive | File |
|---|---|
| Tokens (status, classification, risk, TLP, entity-type maps) | `tokens.ts` |
| Badge / TokenBadge | `Badge.tsx` |
| Button (5 variants × 3 sizes, loading, icon) | `Button.tsx` |
| Card / CardHeader / CardBody / CardFooter | `Card.tsx` |
| Dialog (focus-trap, `aria-modal`, Esc-to-close) | `Dialog.tsx` |
| EmptyState (gradient halo) | `EmptyState.tsx` |
| Skeleton / SkeletonCard (`iiq-shimmer`) | `Skeleton.tsx` |
| Stat (KPI with gradient halo + trend arrow) | `Stat.tsx` |

Tailwind tokens live in `tailwind.config.js`:
- `colors.brand` (violet 50-950), `colors.accent` (cyan), `colors.surface` (dark)
- Semantic: `colors.success / warning / danger / info`
- Shadows: `glow`, `glow-lg`, `glow-cyan`, `elevated`, `soft`
- Backgrounds: `bg-gradient-brand`, `bg-gradient-aurora`, `bg-grid-soft`
- Animations: `animate-pulse-slow`, `animate-shimmer`, `animate-fade-in`, `animate-slide-up`, `animate-glow-pulse`

## Environment

```
VITE_API_URL=http://localhost:8023      # optional override; default proxy targets :8023
```

## Generating screenshots

The backend must be running with `python seed_data.py` already executed, and the frontend dev server running on :5023.

```powershell
npx playwright install chromium      # once
npm run screenshots
```

Output lands in `../project-audit/screenshots/`.
