# Frontend handoff — HireTrack

Verified snapshot: **6 November 2026**, Europe/Istanbul. Owner: **Barkın Yılmaz**. This is a continuation map, not an acceptance certificate or permission to perform remote actions. Recheck GitHub and Git before acting; facts below can become stale.

## Start here

1. Read root `AGENTS.md`, `CONTRIBUTING.md` and applicable directory instructions. If the human supplies different instructions, identify the conflict and follow instruction priority; do not silently invent a team decision.
2. Inspect `git status --short`, current branch, recent commits and diffs. Preserve uncommitted work. Fetch only with authorization; compare against verified current main.
3. Read [personnel plan](../PERSONEL_PLAN.md), [project plan](../PROJECT_PLAN.md), [AWS transition](../architecture/AWS_TRANSITION.md), [decision queue](../decisions.md), [Week 4 report](../reports/barkin/WEEK_04_REPORT.md), [Week 5 report](../reports/barkin/WEEK_05_REPORT.md), and the Issue/PR for the selected task.
4. For behavior consult [requirements](../REQUIREMENTS.md), [use cases](../requirements/USE_CASES.md), [OpenAPI](../../api/openapi.yaml), [integration guide](FRONTEND_API_INTEGRATION.md), [UI Spec Lite](UI_SPEC_LITE.md). For delivery use [syllabus](../CMPE331/syllabus.md) and [charter](../CMPE331/CHARTER.md).
5. State the smallest scoped next action. Do not restart the project, merge unrelated branches, close an Issue based on code alone, or treat this document as authorization.

## Human owner and collaboration

- Barkın owns frontend: candidate portal, staff navigation, forms, recruiter/interviewer views, client state and UI integration. The human communicates in Turkish; code/design documents and default interface are English, with Turkish UI support.
- Style: simple, understandable, functional, restrained teal/light cards; preserve the existing design and reusable components. Employer-authored job content is not automatically translated.
- Efe: PM/backend/data and API; Oğuzhan: workflow/assignment contracts; Kaan: AI/PDF; Umut: QA; Emirhan: DevOps/AWS/security/staging/Project. Do not declare their work complete or change their contracts without agreement.
- User prefers autonomous progress within scope, concise updates and concrete results. Do not repeatedly ask for permission already given. However current repository instructions require task authorization for commit/push/PR/merge classes; past permission does not authorize a future main merge or messages to teammates.
- GitHub Flow is recorded in current repo: small task branch from main, focused PR, independent human review and passing checks. Old personal branches remain; do not delete/migrate them.

## Non-negotiable product boundary

HireTrack is an AI-assisted ATS. AI supports human review; it never hires, rejects, offers, changes pipeline stages, or determines an employment outcome. Candidates must not see AI scores. Staff see uncertainty, processing failure and advisory labels. Server RBAC is mandatory; client route guards are only UX.

Use fictional data only. No resumes, personal candidate data, passwords, tokens, `.env`, raw prompts/responses or secret values in Git, reports or screenshots. Tokens, upload secrets and drafts are memory-only. Do not read local secrets merely to complete a handoff.

## Repository and branch snapshot (6 November 2026)

Workspace used: `C:\HireTrackV1\HireTrack`; remote `https://github.com/bufubro-1/HireTrack`.

- Verified `origin/main`: `37462eca5b7ab635210ee8a681a473c7ff4fbcd6` (6 November 2026).
- **Week 4 PR #51 merged to `main`:** `cdf1b26` (`Merge pull request #51 from bufubro-1/feature/30-frontend-auth-requisitions`), reconciling PR #35/#49 backend endpoints with PR #51's extracted `LiveRequisitions.tsx` and `requisitions.ts` via `561dd2e`.
- **Cloud direction updated (`AWS-DOC-01` / `AWS-PLAN-02`):** `28fa3d1` (PR #52) and `37462ec` align planning and technical guidance with AWS (`AWS-01` target 6 November, `AWS-02` upload/runtime integration 6–13 November, `AWS-03` live quality checks 16–20 November).
- **Active Week 5 branch:** `feature/w5-candidate-application-upload` (branched from `origin/main` `37462ec`), implementing the provider-independent Week 5 candidate application and signed PDF upload client (`frontend/src/applications.ts`, `Application.tsx`, `application-copy.ts`, `jobs.ts`, `App.tsx`, `LiveApplication.test.tsx`) and recording Barkın's `AWS-SHARED-03/04/08` responses in [WEEK_05_REPORT.md](../reports/barkin/WEEK_05_REPORT.md).
- Main backend currently implements `/v1/health`, `/v1/auth/login`, `/v1/auth/me`, `/v1/roles`, `/v1/users`, `/v1/requisitions*`, and `/v1/jobs*` (`backend/app/recruitment.py`), plus AI processing/audit modules. Candidate application/upload endpoints (`/v1/applications*`) remain pending backend implementation in Week 5 (`AWS-02`).

## What exists

| Area | Implementation / boundary |
|---|---|
| Candidate (Demo & Live Week 5 client) | Published jobs (`/jobs`, `/jobs/:id`), filters, details, contact/PDF validation (`<= 5,000,000` bytes, SHA-256). Demo mode clears without network requests. Live mode (`VITE_USE_MOCKS=false`) runs `POST /applications` → `POST /applications/{id}/resume-upload-initiation` (`X-Application-Upload-Secret`) → signed `PUT` with all server-supplied `upload_headers` → `POST /applications/{id}/resume-upload-completion` (`X-Upload-Completion-Token`), preserving the application on upload failure for upload-only retry. |
| Demo recruiter | Overview, applications/filtering, candidate/advisory assessment details, demo draft edit/publish/close. Independent fictional records; not linked to candidate form. |
| Demo interviewer | Assigned interviews, local written feedback, review/edit/completion. No real submission, ratings or stage transition. Criterion names/scale await shared agreement. |
| Live staff requisitions (#51, merged) | Login/profile verification, role/session gates, protected requisition list, create draft, publish, EN/TR loading/empty/error/denied states. |
| Design | Separate static English 15-screen prototype and seven-section UI Spec Lite (`output/pdf/UI_SPEC_LITE.pdf` draft export). |

## Code map and local commands

Frontend stack: React 19, TypeScript, Vite, Tailwind/CSS, Zustand, Axios, React Router and Lucide. No new dependencies were added.

| Path under `frontend/` | Responsibility |
|---|---|
| `src/App.tsx`, `i18n.ts` | Public routes/header/language and role detail entry |
| `src/auth.ts`, `SessionGate.tsx`, `Staff.tsx` | Login, memory session, expiry, persona navigation and staff routes |
| `src/jobs.ts`, `Application.tsx`, `applications.ts` | Public jobs/demo store, candidate form, and live 3-step application/signed PDF upload client |
| `src/JobManagement.tsx`, `requisitions.ts`, `LiveRequisitions.tsx` | Shared validated job form/demo management and protected live requisition client/views |
| `src/components/ui.tsx` | Shared buttons, fields, panels, notices, badges, steps and state messages |
| `src/Interviews.tsx`, `CandidateDetail.tsx`, `demo-applications.ts` | Assigned-interviewer and advisory-detail demos |
| `public/mockups/` | Separate static English prototype, served at `/mockups/index.html` |
| `src/*.test.ts*` | Vitest/Testing Library tests (`62` tests across `9` files, including `LiveRequisitions.test.tsx` and `LiveApplication.test.tsx`) |

From `frontend/`: `pnpm test`, `pnpm lint`, `pnpm build` (or via `.bin` wrappers if `pnpm` is not in the shell `PATH`). Default `VITE_USE_MOCKS=true`. For approved live testing set `VITE_USE_MOCKS=false` and `VITE_API_BASE_URL=http://localhost:8000/v1` in untracked `.env.local` and restart Vite. Never place AWS credentials or server secrets in `VITE_*` variables.

## Evidence and known limitations

- Local checks on 6 November (`feature/w5-candidate-application-upload`): **62 tests across 9 files PASS**, ESLint **PASS**, TypeScript/Vite build **PASS**, `git diff --check` **PASS**.
- Live candidate application tests (`LiveApplication.test.tsx`) verify 3-step submission, SHA-256 digest calculation, dynamic `upload_headers` forwarding on signed `PUT`, upload-only retry on `503` without duplicate `POST /applications`, target re-initiation on `401` completion token expiry, 5 MB file limit and Turkish `422` validation error handling, request cancellation on navigation, and zero `localStorage`/`sessionStorage` writes.
- Backend endpoints for `/v1/applications*` and S3 signed upload verification (`AWS-02`) are still pending backend/cloud implementation; contract tests do not claim live end-to-end or AWS staging acceptance.

## Exact next actions and review gates

1. With user authorization, commit and push `feature/w5-candidate-application-upload` and open the Week 5 frontend PR linking [WEEK_05_REPORT.md](../reports/barkin/WEEK_05_REPORT.md).
2. Share/record Barkın's `AWS-SHARED-03`, `AWS-SHARED-04`, and `AWS-SHARED-08` responses on the shared decision PR (`docs/aws-shared-decisions`) when authorized.
3. Participate in `AWS-01` staging verification (HTTPS, SPA deep links, CORS, and build configuration) once Emirhan and Efe publish the staging URL, and `AWS-02` live upload verification (target: 13 November) once backend `/v1/applications*` and S3 signed headers are live.
4. Prepare Week 6 recruiter candidate detail / advisory AI assessment live views (`9–15 November`) and keep UI Spec Lite aligned for the **15 November Software Design Report** milestone.
