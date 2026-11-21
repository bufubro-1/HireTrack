# Barkın — Week 6 frontend report

Owner: Barkın Yılmaz. Period: 9–15 November 2026.

## Plan before implementation

Tasks:
1. **Week 6 Live Recruiter Application Review & AI Assessment UI:** Implement live staff application list (`/staff/applications`) and candidate detail + AI-assisted assessment view (`/staff/applications/:id`) against the Week 5/6 backend contract (`GET /v1/applications`, `GET /v1/applications/{id}`, `GET /v1/applications/{id}/assessment`), while reconciling the Week 5 candidate application UI (`Application.tsx`, `application-copy.ts`, `App.tsx`, `jobs.ts`, `LiveApplication.test.tsx`) onto the backend intake branch (`b6ff0b1`).
2. **Cross-Team Review Gates:**
   - Review 9 November `AWS-SHARED-03` acceptance scenarios on `origin/docs/aws-shared-decisions` (`664cd71`, PR #55).
   - Review `W5-E01`–`W5-E06` and `WF-API-01` on `origin/feature/w5-application-intake` (`b6ff0b1`, PR #57).
   - Review `SDD-D01` and `AWS-MVP-01` on `origin/docs/sdd-01-ta-review` (`4dd4c59`).

| Work | Planned output | Acceptance/check |
|---|---|---|
| Staff application & assessment API client | `listStaffApplications`, `getStaffApplication`, `getApplicationAssessment` in `frontend/src/applications.ts` | Uses in-memory Bearer token, revokes session on `401`, maps `403`/`404`, discards stale/aborted responses |
| Live application list & candidate assessment views | `frontend/src/LiveApplications.tsx`, routed in `frontend/src/Staff.tsx` | Role/stage filtering, structured profile (`skills`, `experience`, `education`), advisory `fit_rating` shown strictly only when `processing_status === 'completed'`, criteria alignment, qualification gaps, uncertainty & anomaly code display, traceability metadata (`run_id`, `model_version`, `prompt_version`, `schema_version`), EN/TR localization |
| Contract & UI tests | `frontend/src/LiveApplications.test.tsx` + existing `applications.test.ts` and `LiveApplication.test.tsx` | All Vitest suites, ESLint, TypeScript, and Vite production build pass with zero storage writes |

## Dated progress (10 November 2026)

- Created branch `feature/w6-live-applications-assessment` from `origin/feature/w5-application-intake` (`b6ff0b1`).
- Reconciled `frontend/src/applications.ts` so that Efe's W5 upload recovery logic (`412` lost-PUT recovery, `403` expired-PUT renewal, `422` checksum re-initiation) coexists cleanly with our Week 5 candidate portal (`Application.tsx`, `LiveApplication.test.tsx`) and new Week 6 staff API helpers (`listStaffApplications`, `getStaffApplication`, `getApplicationAssessment`).
- Implemented `LiveApplications` and `LiveCandidateDetail` in `frontend/src/LiveApplications.tsx` and wired `/staff/applications` and `/staff/applications/:id` in `frontend/src/Staff.tsx`:
  - Resolves job titles via `/v1/requisitions` for `recruiter`/`administrator` and falls back to public `/v1/jobs` for `hiring_manager` so `hiring_manager` users never trigger a `403` on recruiter-only requisition endpoints.
  - Displays structured candidate profile (`total_experience_years`, `skills`, `experience`, `education`) when present, and falls back to manual-review guidance when absent.
  - Enforces the human-decision and uncertainty boundary: displays `Advisory only` badge, omits `fit_rating` whenever `processing_status !== 'completed'`, surfaces `anomaly_code` and `uncertainty` guidance on `uncertain`/`failed` runs, and displays sanitized traceability metadata (`run_id`, `model_version`, `prompt_version`, `schema_version`).

## Cross-team design & PR reviews (10 November 2026)

### 1. Review of `AWS-SHARED-03` 9 November Acceptance Scenarios (`origin/docs/aws-shared-decisions` @ `664cd71`, PR #55)
- **Verdict:** Approved from the frontend perspective.
- **Confirmation of the 4 review acceptance scenarios:**
  1. Direct browser reload and deep-link navigation on `/jobs/:id`, `/staff/login`, `/staff/jobs`, `/staff/applications`, `/staff/applications/:id`, and `/interviews` returning the SPA shell (`200 index.html`) without breaking asset paths.
  2. Browser API requests (`POST /v1/auth/login`, `GET /v1/auth/me`, `GET /v1/jobs`, `GET /v1/requisitions`, `GET /v1/applications`, `POST /v1/applications`) over the active origin mode (`VITE_API_BASE_URL=/v1` in same-origin CloudFront routing, or explicit CORS in cross-origin mode) without mixed-content or preflight failures.
  3. Presigned S3 `PUT` upload from the browser forwarding exact `upload_headers` (`Content-Type`, `Content-Length`, `x-amz-checksum-sha256`, `If-None-Match: *`) and handling `200`, `403` expired URL renewal, and `412` lost-PUT recovery.
  4. Zero `localStorage`/`sessionStorage` token or secret persistence and clean `401` session revocation handling.

### 2. Review of Week 5 Application Intake & Assessment Slice (`origin/feature/w5-application-intake` @ `b6ff0b1`, PR #57)
- **Verdict:** Approved from the frontend perspective (`W5-E01`–`W5-E06`, `WF-API-01`).
- **Verification notes:**
  - `W5-E01` & `W5-E02`: `frontend/src/applications.ts` forwards exact `upload_headers` (`baseURL: ''`) and keeps `upload_secret` and `completion_token` strictly in memory.
  - `W5-E03` & `W5-E04`: `412` lost-PUT recovery, `403` expired-PUT target renewal, and `422` checksum mismatch re-initiation in `frontend/src/applications.ts` and `frontend/src/applications.test.ts` match the backend object verification state machine.
  - `W5-E05` & `W5-E06`: `GET /v1/applications/{id}/assessment` returns sanitized advisory payloads (`advisory_only: true`, `processing_status`, `anomaly_code`, `profile`, `criteria`, `qualification_gaps`, `uncertainty`, and `fit_rating` only when `completed`), which `LiveCandidateDetail` now renders directly.
  - `WF-API-01`: Removing unverified filter query parameters from `GET /v1/applications` and rejecting unknown query parameters with `422` is clean; `LiveApplications` calls `GET /v1/applications` with no unverified query parameters and filters loaded items client-side.

### 3. Review of Software Design Report TA Alignment (`origin/docs/sdd-01-ta-review` @ `4dd4c59`)
- **Verdict:** Approved from the frontend perspective (`SDD-D01`, `AWS-MVP-01`).
- **Verification notes:**
  - `SDD-D01` (Barkın — UI states review): All four UI state dimensions (staff auth/session state, candidate upload state, AI assessment processing status, and recruitment pipeline stage) are explicitly separated and represented across `frontend/src/auth.ts`, `frontend/src/Application.tsx`, and `frontend/src/LiveApplications.tsx`, including displaying the latest completed assessment alongside any visible diagnostic status.
  - `AWS-MVP-01` (Barkın — same-origin frontend review): Serving the built React SPA at `/` and FastAPI at `/v1` from the same single-EC2 public-IP HTTPS origin is fully supported by configuring `VITE_API_BASE_URL=/v1` at build time while preserving direct presigned S3 `PUT` uploads via `baseURL: ''`.

## Dated progress (13 November 2026 — PR #63 follow-up review fixes)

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
