# HireTrack frontend

**28 November 2026 — Code-freeze status:** All live candidate, recruiter, interviewer, scorecard, candidate-status (`/status`), and user-administration (`/staff/users`) routes described below are merged on `main` (15 Vitest test files / 214 tests; CI pinned to `Node 22.13.0` and `pnpm 11.28.5`). The dated 6–15 November notices and Weeks 2–5 sections below are preserved as historical milestone snapshots.

**6 November 2026 — AWS-DOC-01:** AWS is the target cloud; frontend/API hosting
services and origins remain open. See the [AWS transition record](../docs/architecture/AWS_TRANSITION.md).
The GCS upload flow described below is the retained contract draft, not an
AWS-ready integration. Its provider-specific headers/object verification need
separate review and tests. HTTPS, SPA deep links, explicit CORS and build-time
API configuration must be verified on the chosen host; no AWS deployment is
claimed. Local commands and in-memory secret handling are unchanged.

**8 November 2026 — W5 update:** The local backend now implements application,
staff read and verified upload routes. `src/applications.ts` reuses Barkın's
cached W5 client with the updated completion statuses and retry contract;
see [W5 evidence](../docs/reports/efe/WEEK_05_REPORT.md) and the
[current integration contract](../docs/frontend/FRONTEND_API_INTEGRATION.md).
The dated GCS description above is the earlier baseline.

**10 November 2026 — W5/W6 live candidate & recruiter assessment integration (updated 15 November 2026):**
On `feature/w6-live-applications-assessment`, the merged Week 5 live candidate
application form (`src/Application.tsx`, `src/LiveApplication.test.tsx`, PR #56 / #83)
and the Week 6 live recruiter application list (`/staff/applications`) + candidate
detail and advisory AI assessment screen (`/staff/applications/:id` in
`src/LiveApplications.tsx`, `src/LiveApplications.test.tsx`) are reconciled
with `origin/main`. `GET /v1/applications` consumes `cursor` pagination and
server-side `job_id` / `state` filters aligned with `#86` / PR #138.
See [Barkın's Week 5 report](../docs/reports/barkin/WEEK_05_REPORT.md) and
[Barkın's Week 6 report](../docs/reports/barkin/WEEK_06_REPORT.md).

- On `feature/del04-frontend-workflow-scorecards` ([PR #111](https://github.com/bufubro-1/HireTrack/pull/111), Issues `#93` and `#94`), the DEL-04 human workflow and versioned four-criterion scorecard contracts ([PR #109](https://github.com/bufubro-1/HireTrack/pull/109)) are integrated across `src/applications.ts`, `src/LiveApplications.tsx`, `src/LiveRequisitions.tsx`, and `src/Interviews.tsx` (`src/LiveInterviews.test.tsx`), including `superseded` scorecard list metadata so reopened submissions stay non-reopenable across navigation remounts and fresh reloads without exposing private interviewer draft feedback.

For continuation by another agent, start with [FRONTEND_HANDOFF.md](../docs/frontend/FRONTEND_HANDOFF.md), then verify the current Git/PR state. The [draft UI specification PDF](../output/pdf/UI_SPEC_LITE.pdf) is exported from the Markdown source using `python frontend/scripts/export_ui_spec.py` from the repository root (ReportLab and Windows Arial fonts required). It is a design proposal, not live integration acceptance.

Candidate portal foundation: published role list, title/skill search, location filter, role detail, demo/live application form and PDF upload, and English/Turkish interface. English is the default. Job content is supplied by the employer and is not automatically translated.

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

In preview mode (`VITE_USE_MOCKS=true`), from a role detail, select **Preview application**, enter fictional contact details, and select a sample PDF. Review the details, edit them, or finish the demo. Contact details and file selection exist only in component memory; nothing is transmitted or persisted.

In live mode (`VITE_USE_MOCKS=false`), selecting **Start application** opens `/jobs/:id/apply`. Contact fields follow the `CandidateContact` schema (full name, email, optional phone). File selection checks `.pdf` extension, `application/pdf` MIME when available, nonzero size up to `5,000,000` bytes, and filename length (`5..255`). Submitting computes WebCrypto SHA-256, creates the application (`POST /v1/applications`), requests a signed upload target (`POST /v1/applications/{id}/resume-upload-initiation`), uploads bytes (`PUT upload_url` with returned `upload_headers`), and calls completion (`POST /v1/applications/{id}/resume-upload-completion`). Step-aware retries reuse the existing application grant without creating duplicate applications, lock contact details while allowing replacement of a `422`-rejected PDF once active mutations settle (keeping `disabled={busy}` during in-flight PUT/completion), and recover cleanly from `412` lost-PUT responses, `403` expired PUT URLs, and `401`/`422` completion rejections. Upload/completion secrets remain strictly in memory.

## Staff and interviewer workspaces

Select **Staff sign in** in the header. Preview mode offers **Explore recruiter demo**, with no password entry. Its overview, role list, and application filters use fixed fictional data, independently of the candidate form. Sign out clears the session. Interviewer-only users cannot access this recruiter workspace. **Explore interviewer demo** opens `/interviews`, showing only assigned synthetic candidates. `/interviews/:id/scorecard` supports written feedback, review/edit, and a clearly labeled demo completion that clears feedback without submission or stage changes.

Live mode exposes the internal login form (`POST /v1/auth/login` followed by `GET /v1/auth/me`). Bearer JWTs stay in Zustand memory and passwords are cleared after a request. On same-origin HTTPS deployments (`VITE_API_BASE_URL=/v1`), a separate HttpOnly cookie can restore a session on a protected-route reload for the remainder of the original 15-minute lifetime. The route waits for `POST /v1/auth/restore` and `GET /v1/auth/me` before rendering, redirects on invalid sessions, and offers retry on temporary errors. Sign out calls `POST /v1/auth/logout` to revoke the cookie credential. The UI reports a failed logout and offers retry.

An interrupted logout leaves a non-secret retry flag in tab storage so a reload prompts for logout retry. A `403` from restore or logout returns to sign-in. On a logout `403`, the tab blocks automatic restoration until an explicit login issues a replacement cookie, indicated by `X-Staff-Session-Restorable`. A bearer-only login leaves that block in place. The API requires the exact HTTPS origin in `CORS_ORIGINS` and the browser's same-origin Fetch Metadata header for cookie operations. Prepare the `staff_sessions` TTL index with the operator runtime-index procedure before deploying. Split-origin or plain HTTP local setups retain the existing memory-only sign-in flow. In live mode:
- `/status` (`src/CandidateStatus.tsx`): candidates verify their email and one-time challenge code (`POST /v1/candidate-access/requests`, `POST /v1/candidate-access/verify`) and inspect their own application status (`GET /v1/candidate-access/applications`) without seeing confidential AI assessments or internal notes.
- `/staff/jobs` and `/staff/jobs/new` (`src/LiveRequisitions.tsx`): recruiters and administrators list requisitions, create drafts, and publish openings; recruiters manage job-scoped responsible hiring managers (`GET/PUT /v1/requisitions/{id}/responsible-managers`).
- `/staff/applications` (`src/LiveApplications.tsx`): allows authorized recruitment readers (`recruiter`, `hiring_manager`, `administrator`) to list submitted applications across all `next_cursor` pages (`GET /v1/applications`), filter via `job_id` and `state` query parameters, and inspect processing statuses (`pending`, `processing`, `completed`, `uncertain`, `failed`).
- `/staff/applications/:id` (`src/LiveApplications.tsx`): loads `GET /v1/applications/{id}` and `GET /v1/applications/{id}/assessment`, rendering the structured candidate profile (`skills`, `experience`, `education`, `total_experience_years`), job criteria alignment, qualification gaps, uncertainty guidance, diagnostic anomaly codes, and traceability metadata (`run_id`, `model_version`, `prompt_version`, `schema_version`). The advisory `fit_rating` (`0..100`) is displayed strictly only when `processing_status === 'completed'`. Authorized humans (`recruiter` or responsible `hiring_manager`) can record forward stage transitions (`POST /v1/applications/{id}/transitions`); recruiters can manage interviewer assignments (`GET/PUT /v1/applications/{id}/interviewers`) and reopen submitted scorecards (`POST /v1/applications/{id}/scorecards/{card_id}/reopen`), with both session-scoped receipt tracking and `superseded` metadata preventing duplicate reopens across remounts and reloads.
- `/interviews` and `/interviews/:id/scorecard` (`src/Interviews.tsx`): assigned interviewers view their `Technical Interview` assignments and create, edit, and submit versioned four-criterion scorecards (`technical_knowledge`, `problem_solving`, `solution_reasoning`, `technical_communication`, integer `1..5` rating + written justification) via `POST /v1/applications/{id}/scorecards`, `PATCH /v1/applications/{id}/scorecards/{card_id}`, and `POST /v1/applications/{id}/scorecards/{card_id}/submit`, refreshing `GET /v1/applications/{id}/scorecards` after receipt-only mutations and preserving `format: "legacy"` scorecards read-only.
- `/staff/users` (`src/LiveUsers.tsx`): administrators list internal staff accounts (`GET /v1/users`), create new accounts (`POST /v1/users`), assign roles (`PATCH /v1/users/{id}/roles`), and deactivate/reactivate accounts (`PATCH /v1/users/{id}/status`).

## Week 2 design mockup (Historical)

Open `/mockups/index.html` on the Vite development server for the separate English design prototype, covering candidate, recruiter, AI/pipeline review, and interviewer/scorecard layouts. Its inputs and actions never send or save data. Proposed scorecard criteria and workflow details require team review. See [MOCKUP_BRIEF.md](../docs/frontend/MOCKUP_BRIEF.md) for the instructor request, screen/requirement mapping, open decisions, and validation evidence.

The English [UI_SPEC_LITE.md](../docs/frontend/UI_SPEC_LITE.md) follows the instructor's Markdown standard: application metadata and Purpose, Layout, Components, Actions, Navigation, User Flow, and Notes for every mockup screen. Use it as a portable design input; it distinguishes intended product actions from the prototype's illustrative interactions.

## Week 3 shared screens (Historical)

Reusable fields, buttons, notices, badges, steps, panels, and state messages live in src/components/ui.tsx. Recruiter application rows link to /staff/applications/:id for advisory-only synthetic assessment details, including uncertainty, processing failure, missing record, loading, and retry states. Candidate screens never show AI scores. These local route checks do not demonstrate backend RBAC. Live auth, upload, scorecard submission, pipeline transitions, and persistence remain pending. See [Week 3 report](../docs/reports/barkin/WEEK_03_REPORT.md) for checks and acceptance boundaries.

## Week 4 API preparation (Issue #30, Historical)

With `VITE_USE_MOCKS=false` and `VITE_API_BASE_URL` pointing to a compatible `/v1` backend, staff login leads to `/staff/jobs`; recruiters/administrators can list requisitions, create a draft at `/staff/jobs/new`, and publish drafts. Requests use the in-memory bearer token; a server 401 signs out, 403 denies management, and 422 preserves invalid form input. Requests are cancelled on navigation; cancellation cannot guarantee server rollback. Inspect the list before retrying an uncertain mutation outcome. English and Turkish messages are supported. Demo mode remains the default.

This supersedes the earlier pending staff-screen description for these routes only. Current main backend has no auth/requisition endpoints; draft [PR #35](https://github.com/bufubro-1/HireTrack/pull/35) supplies a proposed backend and overlapping initial UI. This frontend task does not merge that branch. No production readiness, server RBAC, end-to-end or staging verification is claimed. Live editing/closing, candidate upload and scorecard submission remain unavailable. See [Week 4 report](../docs/reports/barkin/WEEK_04_REPORT.md) for actual checks and dependencies.

## Week 5 candidate application and signed upload client (Historical)

In live mode (`VITE_USE_MOCKS=false`), published role details offer **Start application** (`/jobs/:id/apply`). The candidate form validates contact fields and a non-empty `.pdf` up to `5,000,000` bytes (5 MB), computes its SHA-256 digest in the browser, and executes the three-step OpenAPI flow via `src/applications.ts`:

1. `POST /applications` creates the application in the `Applied` stage and returns a one-time `upload_secret` held only in component memory.
2. `POST /applications/{id}/resume-upload-initiation` (with `X-Application-Upload-Secret`) returns the signed `upload_url`, dynamic `upload_headers`, and `completion_token`, followed by a direct `PUT` forwarding all returned `upload_headers` unchanged.
3. `POST /applications/{id}/resume-upload-completion` (with `X-Upload-Completion-Token`) requests server-side byte verification (`202 Accepted`).

If the upload or completion step fails after the application is created, the review screen offers **Retry resume upload** without calling `POST /applications` a second time, preventing duplicate applications. A `403` on signed PUT or `401`/`422` on completion clears the stale target so retry re-initiates using the in-memory `upload_secret`; a `412` on PUT falls through to `POST /applications/{id}/resume-upload-completion` so the backend verifies whether a prior lost-response PUT already uploaded the object; and if the server rejects a PDF with `422`, the candidate can select a replacement `.pdf` while keeping the existing application grant and locked contact fields. Secrets and signed URLs are never written to browser storage or the DOM. Live AWS S3 staging acceptance (`AWS-02`) remains pending cloud/environment verification; see [Week 5 report](../docs/reports/barkin/WEEK_05_REPORT.md).
