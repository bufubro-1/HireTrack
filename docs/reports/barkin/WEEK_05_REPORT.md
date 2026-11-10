# Barkın — Week 5 frontend report

Owner: Barkın Yılmaz. Period: 2–8 November 2026.

## Plan before implementation

Task: W5-03 (Candidate Application & Resume Upload UI) and shared AWS architecture reviews (`AWS-SHARED-03`, `AWS-SHARED-04`, `AWS-SHARED-08`). Sources: [weekly plan](../weekly_plan/WEEK_04_PLAN.md), [personnel plan](../../PERSONEL_PLAN.md), [OpenAPI](../../../api/openapi.yaml), [frontend API integration](../../frontend/FRONTEND_API_INTEGRATION.md), [AWS shared decisions](../../decisions.md).

| Work | Planned output | Acceptance/check |
|---|---|---|
| Published job detail API lookup | `getPublishedJob(id, signal)` in `frontend/src/jobs.ts` | Live role detail fetches `/v1/jobs` without falling back to synthetic demo roles |
| Candidate application & PDF upload client | `frontend/src/applications.ts` (`createCandidateApplication`, `uploadAndCompleteResume`, `computeResumeSha256`) | Strict PDF validation (<= 5 MB), WebCrypto SHA-256, in-memory `upload_secret` and `completion_token`, step-aware upload retry |
| Live candidate application UI | `frontend/src/Application.tsx`, `frontend/src/application-copy.ts`, `frontend/src/App.tsx` | Live mode renders "Apply for this role" (`VITE_USE_MOCKS=false`), handles `404`/`422`/upload failure, reuses existing application grant on upload retry without duplicate `POST /v1/applications`, zero browser storage writes |
| Shared AWS decision responses | `AWS-SHARED-03`, `AWS-SHARED-04`, `AWS-SHARED-08` in `docs/decisions.md` | Recorded on `origin/docs/aws-shared-decisions` (`8d60c1b`) |

## Dated progress

- **6 November 2026:**
  - Implemented candidate application and signed PDF upload workflow on `feature/w5-candidate-application-upload` (`39b181a`).
  - Investigated and resolved a Node 22.13.0 GitHub Actions CI failure in `LiveApplication.test.tsx` where `jsdom`'s `FileReader.readAsArrayBuffer` produced a cross-realm `ArrayBuffer` rejected by Node 22 WebCrypto `crypto.subtle.digest('SHA-256', bytes)`. Normalized bytes through the host realm's `TextEncoder` `Uint8Array` constructor in `frontend/src/applications.ts` (`d238d28`), turning both GitHub Actions checks (`Backend foundation tests` and `Frontend test, lint and build`) green.
  - Recorded frontend owner responses for `AWS-SHARED-03` (same-origin CloudFront `/v1/*` preference), `AWS-SHARED-04` (presigned S3 PUT headers and CORS verification), and `AWS-SHARED-08` (non-blocking public/staff asset hosting) on `origin/docs/aws-shared-decisions` (`8d60c1b`).

## Checks and acceptance

- **6 November (`d238d28` on `feature/w5-candidate-application-upload`):**
  - `vitest run`: **63/63 PASS across 9 test files** (including 7 new contract tests in `frontend/src/LiveApplication.test.tsx`).
  - `eslint .`: **PASS**.
  - `tsc -b && vite build`: **PASS**.
  - GitHub Actions CI on `d238d28`: `Backend foundation tests` **PASS**, `Frontend test, lint and build` **PASS**.
- **8–10 November reconciliation with `origin/feature/w5-application-intake` (`b6ff0b1`):**
  - Efe's Week 5 backend slice (`PR #57`) adopted `frontend/src/applications.ts` and expanded it with `412` lost-PUT recovery, `403` expired-PUT target renewal, `422` checksum-mismatch re-initiation, and `completed | uncertain | failed` completion status propagation (`frontend/src/applications.test.ts`).
  - Reconciled our Week 5 candidate UI (`Application.tsx`, `application-copy.ts`, `App.tsx`, `jobs.ts`, `LiveApplication.test.tsx`) with Efe's expanded `applications.ts` on `feature/w6-live-applications-assessment`.

## Limitations and boundaries

- Candidate contact inputs, `upload_secret`, and `completion_token` remain strictly in component/JavaScript memory (`useRef` / local state) and are never written to `localStorage` or `sessionStorage`.
- Candidate confirmation screens display only the application reference ID and initial pipeline state (`Applied`), never internal AI scores or diagnostic anomaly codes.
