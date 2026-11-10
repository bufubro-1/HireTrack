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
see [W5 evidence](../docs/reports/efe/WEEK_05_REPORT.md) and the
[current integration contract](../docs/frontend/FRONTEND_API_INTEGRATION.md).
The dated GCS description above is the earlier baseline.

**10 November 2026 — W5/W6 live candidate & recruiter assessment integration:**
On `feature/w6-live-applications-assessment`, the Week 5 live candidate
application form (`src/Application.tsx`, `src/LiveApplication.test.tsx`) is
reconciled with the expanded W5 upload client (`src/applications.ts`), and the
Week 6 live recruiter application list (`/staff/applications`) and candidate
detail + advisory AI assessment screen (`/staff/applications/:id` in
`src/LiveApplications.tsx`, `src/LiveApplications.test.tsx`) are implemented.
See [Barkın's Week 5 report](../docs/reports/barkin/WEEK_05_REPORT.md) and
[Barkın's Week 6 report](../docs/reports/barkin/WEEK_06_REPORT.md).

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

In live mode (`VITE_USE_MOCKS=false`), selecting **Start application** opens `/jobs/:id/apply`. Contact fields follow the `CandidateContact` schema (full name, email, optional phone). File selection checks `.pdf` extension, `application/pdf` MIME when available, nonzero size up to `5,000,000` bytes, and filename length (`5..255`). Submitting computes WebCrypto SHA-256, creates the application (`POST /v1/applications`), requests a signed upload target (`POST /v1/applications/{id}/resume-upload-initiation`), uploads bytes (`PUT upload_url` with returned `upload_headers`), and calls completion (`POST /v1/applications/{id}/resume-upload-completion`). Step-aware retries reuse the existing application grant without creating duplicate applications, and recover cleanly from `412` lost-PUT responses, `403` expired PUT URLs, and `401`/`422` completion rejections. Upload/completion secrets remain strictly in memory.

## Staff workspace

Select **Staff sign in** in the header. Preview mode offers **Explore recruiter demo**, with no password entry. Its overview, role list, and application filters use fixed fictional data, independently of the candidate form. Sign out clears the session. Interviewer-only users cannot access this recruiter workspace. **Explore interviewer demo** opens `/interviews`, showing only assigned synthetic candidates. `/interviews/:id/scorecard` supports written feedback, review/edit, and a clearly labeled demo completion that clears feedback without submission or stage changes.

Live mode exposes the internal login form (`POST /v1/auth/login` followed by `GET /v1/auth/me`). Tokens stay in Zustand memory, never browser storage, and passwords are cleared after a request. In live mode:
- `/staff/jobs` and `/staff/jobs/new` (`src/LiveRequisitions.tsx`) allow recruiters and administrators to list requisitions, create drafts, and publish openings.
- `/staff/applications` (`src/LiveApplications.tsx`) allows authorized recruitment readers (`recruiter`, `hiring_manager`, `administrator`) to list submitted applications (`GET /v1/applications`), filter by role and pipeline stage, and inspect processing statuses (`pending`, `processing`, `completed`, `uncertain`, `failed`).
- `/staff/applications/:id` (`src/LiveApplications.tsx`) loads `GET /v1/applications/{id}` and `GET /v1/applications/{id}/assessment`, rendering the structured candidate profile (`skills`, `experience`, `education`, `total_experience_years`), job criteria alignment, qualification gaps, uncertainty guidance, diagnostic anomaly codes, and traceability metadata (`run_id`, `model_version`, `prompt_version`, `schema_version`). The advisory `fit_rating` (`0..100`) is displayed strictly only when `processing_status === 'completed'`.

## Week 2 design mockup

Open `/mockups/index.html` on the Vite development server for the separate English design prototype, covering candidate, recruiter, AI/pipeline review, and interviewer/scorecard layouts. Its inputs and actions never send or save data. See [MOCKUP_BRIEF.md](../docs/frontend/MOCKUP_BRIEF.md) and [UI_SPEC_LITE.md](../docs/frontend/UI_SPEC_LITE.md).
