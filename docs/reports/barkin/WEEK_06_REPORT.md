# Barkın — Week 6 frontend report

Owner: Barkın Yılmaz. Period: 9–15 November 2026.

## Plan before implementation

Tasks:
1. **Week 6 Live Recruiter Application Review & AI Assessment UI (`PR #63`):** Implement live staff application list (`/staff/applications`) and candidate detail + AI-assisted assessment view (`/staff/applications/:id`) against the Week 5/6 backend contract (`GET /v1/applications`, `GET /v1/applications/{id}`, `GET /v1/applications/{id}/assessment`), while reconciling the Week 5 candidate application UI (`Application.tsx`, `application-copy.ts`, `App.tsx`, `jobs.ts`, `LiveApplication.test.tsx`) onto the backend intake branch (`b6ff0b1`).
2. **DEL-04 Human Workflow & Versioned Scorecards UI (`#93` and `#94`):** Consume the new DEL-04 OpenAPI contracts (`PR #109` at `ef72bd2` / `e91eac3`):
   - **Issue #93:** Job-scoped human pipeline transitions (`POST /v1/applications/{id}/transitions` with `operation_id`, `expected_revision`, `expected_state`, `target_state`, optional `reason`), recruiter responsible hiring manager assignment (`GET/PUT /v1/requisitions/{id}/responsible-managers`), and recruiter interviewer assignment (`GET/PUT /v1/applications/{id}/interviewers`).
   - **Issue #94:** Live interviewer workspace (`/interviews`, `/interviews/:id/scorecard`) and recruiter scorecard review/reopen with versioned 4-criterion scorecards (`technical_knowledge`, `problem_solving`, `solution_reasoning`, `technical_communication`, integer `1..5` rating + written justification), draft creation (`POST /v1/applications/{id}/scorecards`), draft editing (`PATCH /v1/applications/{id}/scorecards/{card_id}`), immutable submission (`POST /v1/applications/{id}/scorecards/{card_id}/submit`), recruiter reopening (`POST /v1/applications/{id}/scorecards/{card_id}/reopen`), and read-only legacy scorecard preservation (`format: "legacy"`).
3. **Cross-Team Review Gates:**
   - Review 9 November `AWS-SHARED-03` acceptance scenarios on `origin/docs/aws-shared-decisions` (`664cd71`, PR #55).
   - Review `W5-E01`–`W5-E06` and `WF-API-01` on `origin/feature/w5-application-intake` (`b6ff0b1`, PR #57).
   - Review `SDD-D01` and `AWS-MVP-01` on `origin/docs/sdd-01-ta-review` (`4dd4c59` / `a3d90e6`, PR #62).
   - Review `DEL-04` (`#87` / `#88` backend workflow & scorecards) on `origin/feature/DEL-04-human-workflow` (`ef72bd2` / `e91eac3`, PR #109).

| Work | Planned output | Acceptance/check |
|---|---|---|
| Staff application & assessment API client | `listStaffApplications`, `getStaffApplication`, `getApplicationAssessment` in `frontend/src/applications.ts` | Uses in-memory Bearer token, revokes session on `401`, maps `403`/`404`, discards stale/aborted responses |
| Live application list & candidate assessment views | `frontend/src/LiveApplications.tsx`, routed in `frontend/src/Staff.tsx` | Role/stage filtering, structured profile (`skills`, `experience`, `education`), advisory `fit_rating` shown strictly only when `processing_status === 'completed'`, criteria alignment, qualification gaps, uncertainty & anomaly code display, traceability metadata, EN/TR localization |
| DEL-04 human workflow & assignment UI (`#93`) | `transitionApplication`, `getResponsibleManagers`, `assignResponsibleManagers`, `getApplicationInterviewers`, `assignApplicationInterviewers` in `applications.ts`, `LiveApplications.tsx`, and `LiveRequisitions.tsx` | Sends UUID `operation_id` and `expected_revision`, replays identical `operation_id` on `503`/network retry, prompts reload on `409` conflict |
| DEL-04 versioned 4-criterion scorecards UI (`#94`) | `listApplicationScorecards`, `createScorecardDraft`, `updateScorecardDraft`, `submitScorecardDraft`, `reopenScorecard` in `applications.ts`, `Interviews.tsx`, and `LiveApplications.tsx` | Enforces 4 criteria (`1..5` integer + nonblank justification) before submission, refreshes `GET /scorecards` after receipt-only mutations, preserves `format: "legacy"` as read-only |
| Contract & UI tests | `applications.test.ts`, `LiveApplication.test.tsx`, `LiveApplications.test.tsx`, `LiveInterviews.test.tsx` | All Vitest suites, ESLint, TypeScript, and Vite production build pass with zero storage writes |

## Dated progress (10–13 November 2026)

- **10 November 2026 (`PR #63`, `f3181aa`):**
  - Created branch `feature/w6-live-applications-assessment` from `origin/feature/w5-application-intake` (`b6ff0b1`).
  - Reconciled `frontend/src/applications.ts` with our Week 5 candidate portal (`Application.tsx`, `LiveApplication.test.tsx`) and added Week 6 staff API helpers (`listStaffApplications`, `getStaffApplication`, `getApplicationAssessment`).
  - Implemented `LiveApplications` and `LiveCandidateDetail` in `frontend/src/LiveApplications.tsx` and wired `/staff/applications` and `/staff/applications/:id` in `frontend/src/Staff.tsx`.
- **12 November 2026 (`feature/del04-frontend-workflow-scorecards`, Issues `#93` and `#94`):**
  - Fast-forwarded `feature/w6-live-applications-assessment` to `b7e55a1` (after Efe merged `main` / PR #57 into PR #63) and created `feature/del04-frontend-workflow-scorecards`.
  - Incorporated the `01459cd` same-name, same-size PDF replacement test into `frontend/src/applications.test.ts`.
  - Implemented `#93` human pipeline transitions (`POST /v1/applications/{id}/transitions`), recruiter interviewer assignment (`GET/PUT /v1/applications/{id}/interviewers`), and recruiter responsible hiring manager assignment (`GET/PUT /v1/requisitions/{id}/responsible-managers`) in `frontend/src/applications.ts`, `frontend/src/LiveApplications.tsx`, and `frontend/src/LiveRequisitions.tsx`.
  - Implemented `#94` live interviewer workspace (`/interviews`, `/interviews/:id/scorecard`) in `frontend/src/Interviews.tsx` and recruiter scorecard review/reopen in `frontend/src/LiveApplications.tsx` for the 4 fixed criteria (`technical_knowledge`, `problem_solving`, `solution_reasoning`, `technical_communication`), refreshing `GET /v1/applications/{id}/scorecards` after receipt-only mutations and rendering `format: "legacy"` scorecards read-only.
  - Added contract tests in `frontend/src/LiveApplications.test.tsx` (9 tests) and `frontend/src/LiveInterviews.test.tsx` (3 tests); all **12 test files (87 tests)** passed alongside ESLint, TypeScript, and Vite build.
- **13 November 2026 (`PR #111` review recovery fixes):**
  - Addressed the three P2 workflow recovery defects reported in `@bufubro-1` review `#pullrequestreview-5876120052`:
    1. Isolated per-panel `AbortController` lifecycles (`transitionController`, `interviewerController`, `scorecardController`) in `frontend/src/LiveApplications.tsx` so opening scorecards or interviewer panels does not abort an in-flight transition or leave its button permanently busy.
    2. Preserved confirmed draft, submit, and reopen receipts in `frontend/src/Interviews.tsx` and `frontend/src/LiveApplications.tsx` when the follow-up `GET /v1/applications/{id}/scorecards` fails with `503`, retrying the `GET` before issuing any duplicate `POST`.
    3. Reconciled current authorized application state via `GET /v1/applications/{id}` after an uncertain-outcome transition replay before offering the next stage.
  - Added 4 regression tests in `frontend/src/LiveApplications.test.tsx` (12 tests) and `frontend/src/LiveInterviews.test.tsx` (4 tests); **12 test files (91 tests)**, ESLint, `tsc -b`, `vite build`, and `git diff --check` all pass.
- **13 November 2026 (`PR #63` follow-up review fixes):**
  - Addressed both P2 defects requested on `PR #63`:
    1. Added `cursor` / `next_cursor` pagination to `GET /v1/applications` (`backend/app/applications.py`, `api/openapi.yaml`, `backend/tests/requirements/test_uc02_applications.py`) and updated `listStaffApplications` in `frontend/src/applications.ts` to follow all `next_cursor` pages before local role/stage filtering.
    2. Updated `frontend/src/Application.tsx` so candidates can replace a PDF rejected with `422` at upload completion while retaining the existing application/upload grant and keeping contact details disabled/fixed.
  - Added multi-page (`21` synthetic applications) and rejected-PDF replacement regression tests in `frontend/src/LiveApplications.test.tsx` and `frontend/src/LiveApplication.test.tsx`.

## Cross-team design & PR reviews (10–12 November 2026)

### 1. Review of `AWS-SHARED-03` 9 November Acceptance Scenarios (`origin/docs/aws-shared-decisions` @ `664cd71`, PR #55)
- **Verdict:** Approved from the frontend perspective.
- **Confirmation of the 4 review acceptance scenarios:**
  1. Direct browser reload and deep-link navigation on `/jobs/:id`, `/staff/login`, `/staff/jobs`, `/staff/applications`, `/staff/applications/:id`, and `/interviews` returning the SPA shell (`200 index.html`) without breaking asset paths.
  2. Browser API requests (`POST /v1/auth/login`, `GET /v1/auth/me`, `GET /v1/jobs`, `GET /v1/requisitions`, `GET /v1/applications`, `POST /v1/applications`) over the active origin mode (`VITE_API_BASE_URL=/v1` in same-origin routing, or explicit CORS in cross-origin mode) without mixed-content or preflight failures.
  3. Presigned S3 `PUT` upload from the browser forwarding exact `upload_headers` (`Content-Type`, `Content-Length`, `x-amz-checksum-sha256`, `If-None-Match: *`) and handling `200`, `403` expired URL renewal, and `412` lost-PUT recovery.
  4. Zero `localStorage`/`sessionStorage` token or secret persistence and clean `401` session revocation handling.

### 2. Review of Week 5 Application Intake & Assessment Slice (`origin/feature/w5-application-intake` @ `b6ff0b1`, PR #57)
- **Verdict:** Approved from the frontend perspective (`W5-E01`–`W5-E06`, `WF-API-01`).
- **Verification notes:**
  - `W5-E01`–`W5-E04`: `frontend/src/applications.ts` and `frontend/src/applications.test.ts` match the backend object verification state machine (`412` lost-PUT recovery, `403` expired-PUT renewal, `422` checksum mismatch re-initiation).
  - `W5-E05` & `W5-E06`: `GET /v1/applications/{id}/assessment` returns sanitized advisory payloads rendered by `LiveCandidateDetail`.
  - `WF-API-01`: `LiveApplications` calls `GET /v1/applications` with no unverified query parameters and filters loaded items client-side.

### 3. Review of Software Design Report TA Alignment (`origin/docs/sdd-01-ta-review` @ `4dd4c59` / `a3d90e6`, PR #62)
- **Verdict:** Approved from the frontend perspective (`SDD-D01`, `AWS-MVP-01`).
- **Verification notes:**
  - `SDD-D01` (Barkın — UI states review): All four UI state dimensions (staff auth/session state, candidate upload state, AI assessment processing status, and recruitment pipeline stage) are explicitly separated across `frontend/src/auth.ts`, `frontend/src/Application.tsx`, and `frontend/src/LiveApplications.tsx`.
  - `AWS-MVP-01` (Barkın — same-origin frontend review): Serving the built React SPA at `/` and FastAPI at `/v1` from the same single-EC2 public-IP HTTPS origin is supported by configuring `VITE_API_BASE_URL=/v1` at build time while preserving direct presigned S3 `PUT` uploads via `baseURL: ''`.

### 4. Review of DEL-04 Human Workflow & Versioned Scorecards (`origin/feature/DEL-04-human-workflow` @ `ef72bd2` / `e91eac3`, PR #109)
- **Verdict:** Approved from the frontend perspective (`#87` / `#88` -> `#93` / `#94`).
- **Verification notes:**
  - Optimistic concurrency (`workflow_revision`, `operation_id`, `expected_revision`) and actor-bound replay receipts across transitions, manager/interviewer assignments, and scorecard mutations match our `#93` / `#94` UI implementation.
  - Non-blocking UI observation: because `GET /v1/users` is `administrator`-only while `PUT /v1/requisitions/{id}/responsible-managers` and `PUT /v1/applications/{id}/interviewers` are `recruiter`-only and accept 24-hex ObjectId arrays, the recruiter assignment forms in `#93` accept user ObjectIds directly.

## Follow-up review reconciliation (15 November 2026 — PR #111)

- **Reconciled `feature/del04-frontend-workflow-scorecards` with `origin/main` (`ebbe695`) and `PR #63` (`e25f22c`):**
  - Dropped PR #111's obsolete pagination-only `GET /applications` backend patch (`backend/app/applications.py`, `backend/tests/requirements/test_uc02_applications.py`) and restored `docs/reports/barkin/WEEK_05_REPORT.md` to `origin/main`.
  - Updated `listStaffApplications` in `frontend/src/applications.ts` and `LiveApplicationsContent` in `frontend/src/LiveApplications.tsx` to preserve server-side `job_id`, `state`, and `cursor` query forwarding aligned with `PR #63` / `#86`.
- **Addressed `[P2]` scorecard reopen suppression across remounts and reloads (`#93` / `#94`):**
  - Added optional `superseded?: boolean` metadata on `VersionedScorecard` and `LegacyScorecard` in `api/openapi.yaml`, computed by `public_scorecard` / `list_scorecards` in `backend/app/interview_workflow.py` without exposing interviewer draft contents to recruiter readers, and updated `backend/tests/test_application_workflow.py`.
  - Updated `frontend/src/applications.ts` and `frontend/src/LiveApplications.tsx` to persist reopen state per authenticated session and suppress `Reopen scorecard` whenever `card.superseded === true` or recorded in the session store, with remount and fresh-mount regression coverage in `frontend/src/LiveApplications.test.tsx`.
  - Synced `frontend/README.md` and `docs/frontend/FRONTEND_HANDOFF.md`.
- **Verification & pending dependencies:**
  - Frontend: `vitest run --maxWorkers 1 --no-file-parallelism` (**12/12 test files, 96/96 tests passed**, including `src/LiveApplications.test.tsx` **15/15**), `eslint .` (**PASS**), `tsc -b && vite build` (**PASS**).
  - Backend syntax: `python -m py_compile backend/app/interview_workflow.py backend/tests/test_application_workflow.py` (**PASS**); full backend `pytest` / OpenAPI schema validation relies on GitHub CI because test packages such as `email-validator` and `jsonschema` are absent from the local Python environment.
  - Remaining dependencies: PR #138 (`#86`) merge order before final PR #63 verification, `@umuterginkaya` re-review on PRs #117/#118 (plus PR #111 re-review), and end-to-end browser/MongoDB acceptance under `#93` / `#94` / `#106`.

- **Paginated `/applications` listing (`FR-03` / `FR-04`):**
  - Updated `GET /applications` (`backend/app/applications.py`) and `api/openapi.yaml` (`ApplicationList.next_cursor` and optional `cursor` query parameter) to return keyset-paginated pages using `parse_cursor(cursor)` while keeping unknown query parameters rejected with `422`.
  - Updated `listStaffApplications` (`frontend/src/applications.ts`) to iterate across all `next_cursor` pages (with duplicate-cursor loop guard) so client-side role/stage filtering and detail links operate over the complete result set rather than truncating at the default first 20 items.
  - Added multi-page backend test coverage (`backend/tests/requirements/test_uc02_applications.py`, pending CI / Python `.venv` execution) and frontend regression coverage (`frontend/src/LiveApplications.test.tsx`, 21 synthetic applications across 2 pages).
- **Candidate replacement of rejected PDFs (`FR-11`):**
  - Updated `ApplicationForm` (`frontend/src/Application.tsx`) so once `hasGrant` is true, contact fields (`fullName`, `email`, `phone`) remain locked while selecting a replacement `.pdf` resets only the upload target/checksum state (`target`, `uploaded`, `targetSha256`) and allows resubmitting the PDF against the existing application/grant without creating a duplicate application.
  - Updated `frontend/src/LiveApplication.test.tsx` with regression coverage for replacing a `422`-rejected PDF while keeping the existing grant and fixed contact details.
- **Verification on `feature/w6-live-applications-assessment`:** `vitest` passed `11` files / `81` tests (`7/7` in `LiveApplication.test.tsx`, `7/7` in `LiveApplications.test.tsx`), `eslint .`, `tsc -b`, and `vite build` passed. Python `pytest` was not run locally because `backend/.venv` is absent on this workstation.

## Dated progress (15 November 2026 — main reconciliation & `#86` / PR `#138` alignment)

- **Main reconciliation & documentation preservation:**
  - Merged `origin/main` (`c5cb9ea`, incorporating PRs `#56`, `#82`, `#83`, `#109`, `#115`, `#132`) into `feature/w6-live-applications-assessment` while preserving `docs/reports/barkin/WEEK_05_REPORT.md` untouched against `origin/main`, restoring the historical Week 2–5 sections in `frontend/README.md`, and updating `docs/frontend/FRONTEND_HANDOFF.md` to reflect both the merged candidate upload recovery/in-flight replacement protections and the Week 6 live recruiter screens.
- **Dropped backend/OpenAPI edits per `#86` / PR `#138`:**
  - Confirmed the `GET /v1/applications` pagination and filter contract (`limit`, `cursor`, `job_id`, `state`, and `ApplicationList` `{ items, filters, next_cursor }`) in Issue `#86` and draft PR `#138`.
  - Restored `api/openapi.yaml`, `backend/app/applications.py`, and `backend/tests/requirements/test_uc02_applications.py` to match `origin/main` so `#86` / PR `#138` remains the single backend/contract source of truth and PR `#63` carries only frontend and documentation changes.
- **Server-side filtering & cursor pagination alignment (`#92` / `#63`):**
  - Updated `listStaffApplications` (`frontend/src/applications.ts`) to accept optional `{ job_id?: string; state?: PipelineState }` filters alongside `cursor` pagination, omitting empty values so `422` is not triggered on unfiltered or single-filter requests.
  - Updated `LiveApplicationsContent` (`frontend/src/LiveApplications.tsx`) to pass selected `job_id` and `state` filters to `listStaffApplications`, retain known role IDs across filter switches (`knownJobIds`), and render server-filtered results directly.
  - Updated `frontend/src/LiveApplications.test.tsx` to assert server-side `job_id` and `state` query parameters, multi-page `next_cursor` traversal, and role-dropdown preservation.
- **Verification on `feature/w6-live-applications-assessment` (reconciled with `origin/main` `c5cb9ea`):**
  - `vitest.cmd run --maxWorkers 1 --no-file-parallelism`: **11/11 test files, 84/84 tests passed** (`applications.test.ts`: 13/13, `LiveApplication.test.tsx`: 8/8, `LiveApplications.test.tsx`: 7/7).
  - `eslint.cmd .`, `tsc.cmd -b`, `vite.cmd build`, and `git diff --check`: **PASS** (exit `0`).
  - **Skipped / pending checks:** Backend `pytest` was not executed locally because PR `#63` no longer modifies any `backend/` or `api/` files (all restored to `origin/main`); live server-side pagination/filter execution against `#86` and integrated cloud/browser acceptance remain pending `#86` merge and `#106`.
