# HireTrack frontend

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
the candidate form on this branch remains a demo. Its integration with
Barkın's separate W5 UI branch and live AWS acceptance remain open.
See [W5 evidence](../docs/reports/efe/WEEK_05_REPORT.md) and the
[current integration contract](../docs/frontend/FRONTEND_API_INTEGRATION.md).
The dated GCS description above is the earlier baseline.

For continuation by another agent, start with [FRONTEND_HANDOFF.md](../docs/frontend/FRONTEND_HANDOFF.md), then verify the current Git/PR state. The [draft UI specification PDF](../output/pdf/UI_SPEC_LITE.pdf) is exported from the Markdown source using `python frontend/scripts/export_ui_spec.py` from the repository root (ReportLab and Windows Arial fonts required). It is a design proposal, not live integration acceptance.

Candidate portal foundation: published role list, title/skill search, location filter, role detail, demo application form/review, and English/Turkish interface. English is the default. Job content is supplied by the employer and is not automatically translated.

## Local development

Use Node.js 20.19+ or 22.12+ and pnpm.

```sh
pnpm install
pnpm dev
pnpm test
pnpm lint
pnpm build
```

Copy `.env.example` to `.env.local` if configuration is needed. Default mode uses fictional jobs and visibly labels the preview. Set `VITE_USE_MOCKS=false` to use the implemented `GET /v1/jobs` endpoint. API errors do not silently fall back to demo data. Staff login/requisition screens are implemented; the live candidate form and later assessment screens have separate integration gates.

## Demo application

From a role detail, select **Preview application**, enter fictional contact details, and select a sample PDF. Review the details, edit them, or finish the demo. Contact details and file selection exist only in component memory; nothing is transmitted or persisted. Completing the demo clears them. Navigating away discards the draft.

Contact fields follow the CandidateContact schema (full name, email, optional phone). File selection checks extension, MIME when available, nonzero size, and filename length; authoritative validation belongs on the backend. The limit is 5,000,000 bytes. The reusable request client computes SHA-256, requests a signed target, forwards all returned headers, and calls completion. The backend verifies stored bytes and object version before persisting an extraction job. Upload/completion secrets stay in memory. The demo form does not read or parse the PDF and remains unavailable in live API mode until the separate candidate-form integration is accepted. Backend intake defaults to `503` until reviewed policy and storage configuration are supplied.

## Staff workspace

Select **Staff sign in** in the header. Preview mode offers **Explore recruiter demo**, with no password entry. Its overview, role list, and application filters use fixed fictional data, independently of the candidate form. Sign out clears the session. Interviewer-only users cannot access this recruiter workspace. **Explore interviewer demo** opens `/interviews`, showing only assigned synthetic candidates. `/interviews/:id/scorecard` supports written feedback, review/edit, and a clearly labeled demo completion that clears feedback without submission or stage changes. Criteria and rating scales remain placeholders pending the shared contract. Sessions expire and do not survive reloads.

Live mode exposes the internal login form and uses `POST /auth/login` followed by `GET /auth/me` as specified in OpenAPI. It rejects inactive profiles and invalid token responses. Tokens stay in Zustand memory, never browser storage, and passwords are cleared after a request. This integration is not verified against a running authentication backend, as those endpoints are not yet implemented. The live workspace displays a pending-integration message rather than demo candidate records. Frontend route checks support the UI; backend RBAC must enforce actual data access. No public registration, live job mutations, or hiring decisions are implemented.

In the demo workspace, recruiters and administrators can create/edit drafts, publish, and close openings. Hiring managers have read-only access. Fields follow the requisition schema; qualifications use one item per line. Published changes appear immediately in the public demo portal. Drafts and closed jobs do not appear there. All changes reset on sign out, reload, or a new demo session; no job information is transmitted or saved to browser storage. Week 1 flows and screen inventory are recorded in [FRONTEND_USER_FLOWS.md](../docs/frontend/FRONTEND_USER_FLOWS.md).

The API client follows `../api/openapi.yaml`. No database credentials or server secrets belong in Vite environment variables. Language state is held in Zustand; it resets to English on reload. Hosting must rewrite client routes to `index.html`.

## Week 2 design mockup

Open `/mockups/index.html` on the Vite development server for the separate English design prototype, covering candidate, recruiter, AI/pipeline review, and interviewer/scorecard layouts. Its inputs and actions never send or save data. Proposed scorecard criteria and workflow details require team review. See [MOCKUP_BRIEF.md](../docs/frontend/MOCKUP_BRIEF.md) for the instructor request, screen/requirement mapping, open decisions, and validation evidence.

The English [UI_SPEC_LITE.md](../docs/frontend/UI_SPEC_LITE.md) follows the instructor's Markdown standard: application metadata and Purpose, Layout, Components, Actions, Navigation, User Flow, and Notes for every mockup screen. Use it as a portable design input; it distinguishes intended product actions from the prototype's illustrative interactions.

## Week 3 shared screens

Reusable fields, buttons, notices, badges, steps, panels, and state messages live in src/components/ui.tsx. Recruiter application rows link to /staff/applications/:id for advisory-only synthetic assessment details, including uncertainty, processing failure, missing record, loading, and retry states. Candidate screens never show AI scores. These local route checks do not demonstrate backend RBAC. Live auth, upload, scorecard submission, pipeline transitions, and persistence remain pending. See [Week 3 report](../docs/reports/barkin/WEEK_03_REPORT.md) for checks and acceptance boundaries.

## Week 4 API preparation (Issue #30)

With `VITE_USE_MOCKS=false` and `VITE_API_BASE_URL` pointing to a compatible `/v1` backend, staff login leads to `/staff/jobs`; recruiters/administrators can list requisitions, create a draft at `/staff/jobs/new`, and publish drafts. Requests use the in-memory bearer token; a server 401 signs out, 403 denies management, and 422 preserves invalid form input. Requests are cancelled on navigation; cancellation cannot guarantee server rollback. Inspect the list before retrying an uncertain mutation outcome. English and Turkish messages are supported. Demo mode remains the default.

This supersedes the earlier pending staff-screen description for these routes only. Current main backend has no auth/requisition endpoints; draft [PR #35](https://github.com/bufubro-1/HireTrack/pull/35) supplies a proposed backend and overlapping initial UI. This frontend task does not merge that branch. No production readiness, server RBAC, end-to-end or staging verification is claimed. Live editing/closing, candidate upload and scorecard submission remain unavailable. See [Week 4 report](../docs/reports/barkin/WEEK_04_REPORT.md) for actual checks and dependencies.

## Week 5 candidate application and signed upload client

In live mode (`VITE_USE_MOCKS=false`), published role details offer **Start application** (`/jobs/:id/apply`). The candidate form validates contact fields and a non-empty `.pdf` up to `5,000,000` bytes (5 MB), computes its SHA-256 digest in the browser, and executes the three-step OpenAPI flow via `src/applications.ts`:

1. `POST /applications` creates the application in the `Applied` stage and returns a one-time `upload_secret` held only in component memory.
2. `POST /applications/{id}/resume-upload-initiation` (with `X-Application-Upload-Secret`) returns the signed `upload_url`, dynamic `upload_headers`, and `completion_token`, followed by a direct `PUT` forwarding all returned `upload_headers` unchanged.
3. `POST /applications/{id}/resume-upload-completion` (with `X-Upload-Completion-Token`) requests server-side byte verification (`202 Accepted`).

If the upload or completion step fails after the application is created, the review screen offers **Retry resume upload** without calling `POST /applications` a second time, preventing duplicate applications. A `403` on signed PUT or `401`/`422` on completion clears the stale target so retry re-initiates using the in-memory `upload_secret`; a `412` on PUT falls through to `POST /applications/{id}/resume-upload-completion` so the backend verifies whether a prior lost-response PUT already uploaded the object; and if the server rejects a PDF with `422`, the candidate can select a replacement `.pdf` while keeping the existing application grant and locked contact fields. Secrets and signed URLs are never written to browser storage or the DOM. Live AWS S3 staging acceptance (`AWS-02`) remains pending cloud/environment verification; see [Week 5 report](../docs/reports/barkin/WEEK_05_REPORT.md).
