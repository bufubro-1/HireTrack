# HireTrack frontend

**6 November 2026 — AWS-DOC-01:** AWS is the target cloud; frontend/API hosting
services and origins remain open. See the [AWS transition record](../docs/architecture/AWS_TRANSITION.md).

**8 November 2026 — W5 update:** The local backend implements application,
staff read and verified upload routes. See [W5 evidence](../docs/reports/efe/WEEK_05_REPORT.md)
and the [current integration contract](../docs/frontend/FRONTEND_API_INTEGRATION.md).

**10–12 November 2026 — W5/W6 & DEL-04 (#93/#94) frontend integration:**
- On `feature/w6-live-applications-assessment` ([PR #63](https://github.com/bufubro-1/HireTrack/pull/63)), the Week 5 live candidate application form (`src/Application.tsx`, `src/LiveApplication.test.tsx`) is reconciled with the expanded W5 upload client (`src/applications.ts`), and the Week 6 live recruiter application list (`/staff/applications`) and candidate detail + advisory AI assessment screen (`/staff/applications/:id` in `src/LiveApplications.tsx`, `src/LiveApplications.test.tsx`) are implemented.
- On `feature/del04-frontend-workflow-scorecards` (Issues `#93` and `#94`), the DEL-04 human workflow and versioned four-criterion scorecard contracts ([PR #109](https://github.com/bufubro-1/HireTrack/pull/109)) are integrated across `src/applications.ts`, `src/LiveApplications.tsx`, `src/LiveRequisitions.tsx`, and `src/Interviews.tsx` (`src/LiveInterviews.test.tsx`).
- See [Barkın's Week 5 report](../docs/reports/barkin/WEEK_05_REPORT.md) and [Barkın's Week 6 report](../docs/reports/barkin/WEEK_06_REPORT.md).

For continuation by another agent, start with [FRONTEND_HANDOFF.md](../docs/frontend/FRONTEND_HANDOFF.md), then verify the current Git/PR state.

## Local development

Use Node.js 20.19+ or 22.12+ and pnpm.

```sh
pnpm install
pnpm dev
pnpm test
pnpm lint
pnpm build
```

Copy `.env.example` to `.env.local` if configuration is needed. Default mode uses fictional jobs and visibly labels the preview. Set `VITE_USE_MOCKS=false` to use the implemented `/v1` API endpoints. API errors do not silently fall back to demo data.

## Demo and live candidate application

In preview mode (`VITE_USE_MOCKS=true`), from a role detail, select **Preview application**, enter fictional contact details, and select a sample PDF. Nothing is transmitted or persisted.

In live mode (`VITE_USE_MOCKS=false`), selecting **Start application** opens `/jobs/:id/apply`. Submitting computes WebCrypto SHA-256, creates the application (`POST /v1/applications`), requests a signed upload target (`POST /v1/applications/{id}/resume-upload-initiation`), uploads bytes (`PUT upload_url` with returned `upload_headers`), and calls completion (`POST /v1/applications/{id}/resume-upload-completion`). Step-aware retries reuse the existing application grant without creating duplicate applications, and recover cleanly from `412` lost-PUT responses, `403` expired PUT URLs, and `401`/`422` completion rejections. Upload/completion secrets remain strictly in memory.

## Staff and interviewer workspaces

Live mode exposes the internal login form (`POST /v1/auth/login` followed by `GET /v1/auth/me`). Tokens stay in Zustand memory, never browser storage, and passwords are cleared after a request:
- `/staff/jobs` and `/staff/jobs/new` (`src/LiveRequisitions.tsx`): recruiters and administrators list requisitions, create drafts, and publish openings; recruiters manage job-scoped responsible hiring managers (`GET/PUT /v1/requisitions/{id}/responsible-managers`).
- `/staff/applications` (`src/LiveApplications.tsx`): authorized recruitment readers (`recruiter`, `hiring_manager`, `administrator`) list submitted applications (`GET /v1/applications`), filter by role and pipeline stage, and inspect processing statuses.
- `/staff/applications/:id` (`src/LiveApplications.tsx`): loads `GET /v1/applications/{id}` and `GET /v1/applications/{id}/assessment`, rendering the structured candidate profile, job criteria alignment, qualification gaps, uncertainty guidance, diagnostic anomaly codes, and traceability metadata. The advisory `fit_rating` (`0..100`) is displayed strictly only when `processing_status === 'completed'`. Authorized humans (`recruiter` or responsible `hiring_manager`) can record forward stage transitions (`POST /v1/applications/{id}/transitions`); recruiters can manage interviewer assignments (`GET/PUT /v1/applications/{id}/interviewers`) and reopen submitted scorecards (`POST /v1/applications/{id}/scorecards/{card_id}/reopen`).
- `/interviews` and `/interviews/:id/scorecard` (`src/Interviews.tsx`): assigned interviewers view their `Technical Interview` assignments and create, edit, and submit versioned four-criterion scorecards (`technical_knowledge`, `problem_solving`, `solution_reasoning`, `technical_communication`, integer `1..5` rating + written justification) via `POST /v1/applications/{id}/scorecards`, `PATCH /v1/applications/{id}/scorecards/{card_id}`, and `POST /v1/applications/{id}/scorecards/{card_id}/submit`, refreshing `GET /v1/applications/{id}/scorecards` after receipt-only mutations and preserving `format: "legacy"` scorecards read-only.
