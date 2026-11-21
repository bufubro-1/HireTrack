# Barkın — Week 5 Work Report

**Owner:** Barkın Yılmaz — Frontend Engineer<br/>
**Period:** 2–8 November 2026<br/>
**Initial plan date:** 6 November 2026<br/>
**Last updated:** 6 November 2026<br/>
**Branch:** `feature/w5-candidate-application-upload` (base: `origin/main` `37462ec`)

**Start-of-week branch synchronization:** On 6 November, the remote repository (`git fetch origin`) was checked; Week 4 PR #51 (`feature/30-frontend-auth-requisitions`) was merged into `origin/main` via `cdf1b26`, and `origin/main` advanced to `37462ec` with AWS transition updates. Without deleting or overwriting existing local branches, the new task branch `feature/w5-candidate-application-upload` was created from `origin/main` (`37462ec`). At the start, all 56 existing frontend tests passed.

Sources: [Personnel plan](../../PERSONEL_PLAN.md), [current project plan](../../PROJECT_PLAN.md), [WBS](../../planning/WBS.md), [OpenAPI](../../../api/openapi.yaml), [API integration guide](../../frontend/FRONTEND_API_INTEGRATION.md), [UI Spec Lite](../../frontend/UI_SPEC_LITE.md), [AWS transition record](../../architecture/AWS_TRANSITION.md), and [shared decision queue](../../decisions.md).

## Before starting work: plan

| Task / requirement | Detailed steps and expected output | Acceptance criteria | Dependency / shared decision | Planned verification |
|---|---|---|---|---|
| W5-FE-01 — Live candidate application and PDF upload client (`FR-03–05`, `UC-02`) | Provider-agnostic 3-step live application (`POST /applications`), signed upload initiation (`POST /applications/{id}/resume-upload-initiation` + SHA-256), direct `PUT` with dynamic `upload_headers`, and completion (`POST /applications/{id}/resume-upload-completion`) flow across `frontend/src/applications.ts`, `Application.tsx`, `application-copy.ts`, `jobs.ts`, and `App.tsx` | 5 MB (`5,000,000` bytes) and `.pdf` validation; `upload_secret` and `completion_token` kept in memory only; on upload failure, retry only the resume upload without creating a duplicate application; never display AI scores on the candidate view | Live end-to-end acceptance depends on Efe's Week 5 application/upload backend endpoints and the `AWS-02` contract | Vitest contract tests (`LiveApplication.test.tsx`), existing 56 regression tests, ESLint, and Vite/TS build |
| AWS-01 / AWS-02 & `AWS-TEAM-01` (`AWS-SHARED-03`, `04`, `08`) frontend decisions and readiness (`FR-04/05/16`, `NFR-04`) | Record the frontend position on API routes required for live mode transition, SPA deep-links, explicit CORS origins, dynamic forwarding of signed upload headers, and user error/retry behavior | No AWS secrets exposed to the browser; IAM-health does not replace login; client sends all `upload_headers` unmodified | Efe (`API/auth/upload`), Emirhan (`AWS staging/CORS/S3`), Kaan (`PDF/AI`), Umut (`QA`) | Static code/contract alignment and contract tests |

This section records the plan; it does not imply live backend or AWS staging acceptance.

## Dated progress and completed work

| Date | Task | Actual output | PR / Project / decision link | Status |
|---|---|---|---|---|
| 6 November 2026 | W4-03 / Issue #30 closure verification | PR #51 (`feature/30-frontend-auth-requisitions`) merged into `origin/main` with reconciliation commit `561dd2e` and merge commit `cdf1b26`; `Staff.tsx` preserved the decoupled `LiveRequisitions` component | [PR #51](https://github.com/bufubro-1/HireTrack/pull/51), `cdf1b26` | Merged into `main`; live AWS staging acceptance tracked under `AWS-01` |
| 6 November 2026 | W5-FE-01 — Live candidate application and PDF upload client | Completed live candidate flow in `applications.ts` (SHA-256, 5 MB limit, in-memory `upload_secret`/`completion_token`, `PUT` with dynamic `upload_headers`, `401` target renewal, and upload retry preserving the single application), `Application.tsx`, `application-copy.ts`, `jobs.ts` (`getJob`), and `App.tsx`; added 6 new contract tests | `feature/w5-candidate-application-upload` (PR to be opened after approval) | Local code and 62/62 tests completed; live API connection awaits Efe's W5 backend endpoints |
| 6 November 2026 | `AWS-SHARED-03`, `04`, `08` frontend decision responses | Recorded dated frontend input matching the `AWS-TEAM-01` format in the shared decisions section below | [Decision queue](../../decisions.md), `origin/docs/aws-shared-decisions` | Frontend position ready; awaiting approval from other owners |

## Test and review evidence

| Date | Command or check | Actual result | Limitation / open risk |
|---|---|---|---|
| 6 November 2026 | `vitest run` (`frontend/`) | **PASS — 62/62 tests (9 files)** (`56` existing regression + `6` new `LiveApplication.test.tsx` tests) | Synthetic Axios contract tests; not proof of live backend/S3/MongoDB integration |
| 6 November 2026 | `eslint .` (`frontend/`) | **PASS** (0 warnings/errors) | Static code analysis |
| 6 November 2026 | `tsc -b && vite build` (`frontend/`) | **PASS** (`dist/` generated) | Missing `File.prototype.arrayBuffer` in jsdom was caught during initial testing and fixed with a `FileReader` fallback, verifying full transmission of the 30-byte synthetic PDF |
| 6 November 2026 | `git diff --check` | **PASS** | Whitespace/formatting check |

## Shared decision responses (`AWS-TEAM-01` — Barkın / `magicontroll`, 6 November 2026)

1. **`AWS-SHARED-03` (Live UI/API routes, JWT flow, CORS, and SPA routing):**
   - **Selected option / recommendation:** Keep default `VITE_USE_MOCKS=true` (demo mode) until reviewed live backend endpoints are ready and verified; the IAM-protected `/v1/health` smoke test does not replace user login or live product mode. Live mode (`VITE_USE_MOCKS=false`) connects exclusively to the FastAPI `/v1` origin via `VITE_API_BASE_URL`; under no circumstances are persistent or temporary AWS IAM credentials or server secrets (including `VITE_*`) exposed to the browser.
   - **Rationale:** Client-side role checks are for UX only (`FR-16`, `NFR-03/04`); the JWT is kept strictly in memory (`useAuth`) and the session is cleared immediately on a `401` response.
   - **Affected API/code/plan/test:** Routes used in live mode: `POST /v1/auth/login`, `GET /v1/auth/me`, `GET/POST /v1/requisitions`, `POST /v1/requisitions/{id}/publish`, `GET /v1/jobs`, `GET /v1/jobs/{id}`, `POST /v1/jobs`, followed in the candidate flow by `POST /v1/applications`, `POST /v1/applications/{id}/resume-upload-initiation`, signed `PUT`, and `POST /v1/applications/{id}/resume-upload-completion`. At the hosting layer (CloudFront/Amplify), all SPA routes (`/jobs/:id`, `/jobs/:id/apply`, `/staff/*`, `/interviews/*`) must fall back to `index.html`, and explicit CORS (`Authorization`, `Content-Type`, `X-Application-Upload-Secret`, `X-Upload-Completion-Token`) must be configured on API Gateway/FastAPI for the selected HTTPS frontend origin only.
   - **Follow-up owner and target date:** Barkın (frontend), Efe (API/auth), Emirhan (staging/CORS), Umut (acceptance testing) — target: `AWS-01` staging verification and **13 November `AWS-02` milestone delivery**.

2. **`AWS-SHARED-04` (Signed PDF upload/completion headers, CORS, and error/retry behavior):**
   - **Selected option / recommendation:** The `frontend/src/applications.ts` client is designed to be provider-agnostic: it computes the PDF byte length (`1..5,000,000` bytes) and `SHA-256` digest, and attaches **all** signed headers present in the `upload_headers` dictionary of the `resume-upload-initiation` response (`Content-Type` and any GCS- or S3-specific conditional/checksum headers) unmodified to the signed `upload_url` `PUT` request.
   - **Rationale:** The client does not hardcode GCS headers; therefore, once Efe and Emirhan finalize S3 signed headers in `api/openapi.yaml`, the frontend operates under the same contract without further code changes. When the upload or `complete-upload` fails (`503`, network error, or expired `401` completion token), the existing `applicationId` and in-memory `upload_secret` are preserved so that **only the upload step is retried (`Retry resume upload`) without creating a second application (`POST /applications`)**.
   - **Affected API/code/plan/test:** `frontend/src/applications.ts`, `frontend/src/Application.tsx`, `frontend/src/LiveApplication.test.tsx`; the S3 bucket CORS policy must allow the `PUT` method and all headers in `upload_headers` from the selected frontend origin.
   - **Follow-up owner and target date:** Efe (contract), Emirhan (S3/CORS/security), Barkın (client), Kaan (PDF/AI), Umut (negative/retry tests) — target: **13 November `AWS-02`**.

3. **`AWS-SHARED-08` (Impact of staging selection and timeline on frontend deliverables):**
   - **Selected option / recommendation:** Week 5's provider-agnostic candidate application and PDF upload client (`W5-FE-01`) is complete with local contract tests; AWS service selection does not block local frontend development. Live browser acceptance, however, depends on the `AWS-01` (staging/CORS/SPA verification of the current working build) and `AWS-02` (13 November live S3 upload milestone) gates.
   - **Follow-up owner and target date:** Efe and Emirhan (budget/service decision: 6 November), Barkın (staging UI/CORS verification: `AWS-01` / `AWS-02` 13 November).

## Carry-over items, blockers, and decisions

| Topic | Owner | Next step / target date | Source or evidence |
|---|---|---|---|
| Live implementation of Week 5 application and upload backend endpoints (`POST /applications`, `initiation`, `completion`) | Efe / Kaan | Live candidate application + PDF upload browser test with `VITE_USE_MOCKS=false` once backend endpoints are ready | `api/openapi.yaml`, `AWS-02` (13 November) |
| SPA routes and CORS verification on `AWS-01` staging deployment | Emirhan / Barkın / Umut | Verify `/`, `/jobs/:id`, `/staff/login` deep-links and CORS once staging URL is shared | [AWS transition record](../../architecture/AWS_TRANSITION.md) |
| `W2-O02` scorecard criteria names, 1–5 scale, and correction policy | Efe / Oğuzhan / Barkın / Umut | Wire into the Week 7 scorecard screen once the shared decision is approved | [Decision queue](../../decisions.md) |

## End-of-week PR and main merge

**Week 4 PR:** [PR #51](https://github.com/bufubro-1/HireTrack/pull/51) — merged into `main` on 6 November 2026 via merge commit `cdf1b26`.<br/>
**Week 5 Task Branch:** `feature/w5-candidate-application-upload` (ready locally; commit/push and PR to follow user authorization).<br/>
**Human review and checks:** Local `62/62` Vitest tests, `eslint`, and `tsc -b && vite build` PASS.<br/>
**Commit merged into main:** Week 5 branch not yet merged.

## Follow-up review fixes & main merge (13 November 2026 — PR #56)

- **Resolved merge conflict with `origin/main`:** Merged `origin/main` into `feature/w5-candidate-application-upload` and preserved `origin/main`'s `frontend/src/applications.ts` and `frontend/src/applications.test.ts` (strict `Applied` response validation, expanded `ProcessingStatus`, `targetSha256` digest tracking, `403` expired-PUT renewal, `412` lost-PUT completion verification, and `401`/`422` upload-state reset), while reconciling `frontend/README.md`.
- **Resolved all three P2 `CHANGES_REQUESTED` findings from `@bufubro-1`:**
  1. **Expired signed PUT renewal (`403`):** Covered in `frontend/src/applications.ts` and `frontend/src/applications.test.ts` (`renews an expired PUT target after 403 while keeping the application`).
  2. **Lost PUT acknowledgement (`412`) recovery:** Covered in `frontend/src/applications.ts` and `frontend/src/applications.test.ts` (`recovers a lost PUT acknowledgement by verifying the existing object after 412` and `does not accept a pre-existing object when backend verification rejects it`).
  3. **Candidate replacement of `422`-rejected PDFs without duplicate application creation:** Updated `frontend/src/Application.tsx` (`ApplicationForm` locks contact inputs once `hasGrant` is true, resets `target` / `uploaded` / `targetSha256` on file change, and exposes `.file-picker` during `step === 'review'`) and added regression coverage in `frontend/src/LiveApplication.test.tsx`.
- **Verification on `feature/w5-candidate-application-upload`:**
  - `vitest run`: **10/10 test files, 74/74 tests passed** (`applications.test.ts`: 11/11, `LiveApplication.test.tsx`: 7/7).
  - `eslint .`: **PASS**.
  - `tsc -b && vite build`: **PASS** (`built in 3.32s`).
