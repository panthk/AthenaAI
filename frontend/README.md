# Athena AI — Frontend

Next.js (App Router) + TypeScript (strict) + Tailwind CSS. This is **Milestone
3**: the research workspace UI — prompt box, staged progress, the structured
report with inline citations and confidence, a source viewer, research history,
refine, and Markdown/PDF export. It talks to the backend over REST.

## Requirements

- Node.js 18.18+ (or 20+)
- The Athena backend running (default `http://localhost:8000`)

## Setup

```bash
cd frontend
npm install
cp .env.local.example .env.local   # points at the backend; default is fine
```

## Run

```bash
npm run dev          # http://localhost:3000
```

Make sure the backend is running and its CORS allows `http://localhost:3000`
(the default in `backend/app/config.py`).

## Scripts

| Command             | Purpose                                  |
| ------------------- | ---------------------------------------- |
| `npm run dev`       | Dev server                               |
| `npm run build`     | Production build (also type-checks)      |
| `npm run typecheck` | `tsc --noEmit`                           |
| `npm run test`      | Vitest unit + component tests            |
| `npm run test:e2e`  | Playwright e2e (needs the app running)   |

The Vitest suite covers pure lib logic and React component rendering (happy +
failure paths). The Playwright e2e suite (`e2e/`) drives a real browser; run
`npx playwright install chromium` once, start the backend + frontend, then
`npm run test:e2e`.

## Layout

```
app/
  layout.tsx                 shell + header
  page.tsx                   main page (prompt, examples, history)
  research/[id]/page.tsx     results page (polls, report, sources, refine, export)
components/                  ReportView, SourcePanel, ProgressIndicator, …
lib/
  types.ts                   mirrors backend contracts
  api.ts                     typed REST client
  citations.ts               splits [S1] markers for inline linking
  status.ts                  maps pipeline statuses to progress UI
tests/                       Vitest unit tests
```

## Notes

- Full component/e2e tests (React Testing Library + Playwright) are Milestone 4;
  Milestone 3 ships Vitest unit tests for the pure lib logic (citations, status,
  API client).
