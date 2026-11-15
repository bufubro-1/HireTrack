# Frontend handoff — HireTrack

Verified snapshot: **15 November 2026**, Europe/Istanbul. Owner: **Barkın Yılmaz**. This is a continuation map, not an acceptance certificate or permission to perform remote actions. Recheck GitHub and Git before acting; facts below can become stale.

## Start here

1. Read root `AGENTS.md`, `CONTRIBUTING.md` and applicable directory instructions. If the human supplies different instructions, identify the conflict and follow instruction priority; do not silently invent a team decision.
2. Inspect `git status --short`, current branch, recent commits and diffs. Preserve uncommitted work. Fetch only with authorization; compare against verified current main.
3. Read [personnel plan](../PERSONEL_PLAN.md), current [weekly plan](../reports/weekly_plan/WEEK_04_PLAN.md), [backlog](../reports/backlog/WEEK_04_BACKLOG.md), [decision queue](../decisions.md), [Week 4 report](../reports/barkin/WEEK_04_REPORT.md), [Week 5 report](../reports/barkin/WEEK_05_REPORT.md), [Week 6 report](../reports/barkin/WEEK_06_REPORT.md), and the Issue/PR for the selected task.
4. For behavior consult [requirements](../REQUIREMENTS.md), [use cases](../requirements/USE_CASES.md), [OpenAPI](../../api/openapi.yaml), [integration guide](FRONTEND_API_INTEGRATION.md), [UI Spec Lite](UI_SPEC_LITE.md). For delivery use [syllabus](../CMPE331/syllabus.md) and [charter](../CMPE331/CHARTER.md).
5. State the smallest scoped next action. Do not restart the project, merge unrelated branches, close an Issue based on code alone, or treat this document as authorization.

## Human owner and collaboration

- Barkın owns frontend: candidate portal, staff navigation, forms, recruiter/interviewer views, client state and UI integration. The human communicates in Turkish; per `AGENTS.md` §12, all repository deliverables, documentation, code comments, commit messages, and PR/review texts must be written in English, with English/Turkish UI localization preserved.
- Style: simple, understandable, functional, restrained teal/light cards; preserve the existing design and reusable components. Employer-authored job content is not automatically translated.
- Efe: PM/backend/data and API; Oğuzhan: workflow/assignment contracts; Kaan: AI/PDF; Umut: QA; Emirhan: DevOps/security/staging/Project. Do not declare their work complete or change their contracts without agreement.
- User prefers autonomous progress within scope, concise updates and concrete results. Do not repeatedly ask for permission already given. However current repository instructions require task authorization for commit/push/PR/merge classes; past permission does not authorize a future main merge or messages to teammates.
- GitHub Flow is recorded in current repo: small task branch from main (or the active backend dependency branch when explicitly coordinated), focused PR, independent human review and passing checks. Old personal branches remain; do not delete/migrate them.

## Non-negotiable product boundary

HireTrack is an AI-assisted ATS. AI supports human review; it never hires, rejects, offers, changes pipeline stages, or determines an employment outcome. Candidates must not see AI scores. Staff see uncertainty, processing failure and advisory labels. Server RBAC is mandatory; client route guards are only UX.

Use fictional data only. No resumes, personal candidate data, passwords, tokens, `.env`, raw prompts/responses or secret values in Git, reports or screenshots. Tokens, upload secrets and drafts are memory-only. Do not read local secrets merely to complete a handoff.

## Repository and branch snapshot

Workspace used: `C:\HireTrackV1\HireTrack`; remote `https://github.com/bufubro-1/HireTrack`.

- Verified `origin/main`: `c5cb9ea` (includes merged Week 5 upload UI/recovery `#56`/`#82`/`#83`, DEL-04 workflow/scorecards backend `#109`, candidate own-status backend `#115`, admin bootstrap `#132`, and S3/SES runtime modules).
- Active Week 6 branch (PR #63): `feature/w6-live-applications-assessment` (reconciled with `origin/main` `c5cb9ea`), adding the live recruiter application list (`/staff/applications`) and candidate detail/assessment screens (`LiveApplications.tsx`, `LiveApplications.test.tsx`) while aligning `GET /v1/applications` (`cursor`, `job_id`, `state`) with `#86` / PR #138 and dropping backend/OpenAPI edits from PR #63.
- Parallel follow-up branches (separate PRs): `feature/del04-frontend-workflow-scorecards` (PR #111), `feature/95-candidate-own-status` (PR #117), and `feature/96-admin-user-role-management` (PR #118).

## What exists

| Area | Implementation / boundary |
|---|---|
| Candidate | Published jobs, filters, details, contact/PDF selection, review/edit/demo completion in demo mode; live mode (`VITE_USE_MOCKS=false`) fetches published role detail via `GET /v1/jobs/{id}` and submits applications + presigned PDF uploads via `POST /v1/applications`, `POST /v1/applications/{id}/resume-upload-initiation`, `PUT upload_url`, and `POST /v1/applications/{id}/resume-upload-completion` (preserving grants across `412`/`403`/`422` recovery and replacement of `422`-rejected PDFs once active mutations settle, with `disabled={busy}` during in-flight uploads). |
| Demo recruiter | Overview, applications/filtering, candidate/advisory assessment details, demo draft edit/publish/close. Independent fictional records; not linked to candidate form. |
| Demo interviewer | Assigned interviews, local written feedback, review/edit/completion. No real submission, ratings or stage transition. Criterion names/scale await shared agreement. |
| Live-mode preparation (#51, #56, W6 / #63) | Login/profile verification, role/session gates, protected requisition list/create/publish (`LiveRequisitions.tsx`), live candidate application & PDF upload (`Application.tsx`, `applications.ts`), and live staff application list (`/staff/applications`, cursor pagination + server-side `job_id`/`state` filters aligned with `#86`/PR `#138`) + candidate profile and AI-assisted assessment detail (`/staff/applications/:id` in `LiveApplications.tsx`) with EN/TR loading/empty/error/denied/uncertain/failed states. |
| Design | Separate static English 15-screen prototype and seven-section UI Spec Lite. Includes future proposed flows beyond implemented React. Updated login/job-management states and narrow-screen fix. |

## Code map and local commands

Frontend stack: React 19, TypeScript, Vite, Tailwind/CSS, Zustand, Axios, React Router and Lucide.

| Path under `frontend/` | Responsibility |
|---|---|
| `src/App.tsx`, `i18n.ts` | Public routes/header/language |
| `src/auth.ts`, `SessionGate.tsx`, `Staff.tsx` | Login, memory session, expiry, persona navigation and staff routes |
| `src/jobs.ts`, `Application.tsx`, `application-copy.ts`, `JobManagement.tsx` | Public jobs/demo store, candidate form (demo + live API mode), shared validated job form/demo management |
| `src/requisitions.ts`, `LiveRequisitions.tsx` | Protected API client/list/create/publish for job requisitions |
| `src/applications.ts`, `LiveApplications.tsx` | Candidate application + signed PDF upload client (with `412`/`403`/`422` recovery), and protected staff application list, candidate detail, structured profile, and advisory AI assessment views |
| `src/components/ui.tsx` | Shared buttons, fields, panels, notices, badges, steps and state messages |
| `src/Interviews.tsx`, `CandidateDetail.tsx`, `demo-applications.ts` | Assigned-interviewer and advisory-detail demos |
| `public/mockups/` | Separate static English prototype, served at `/mockups/index.html` |
| `src/*.test.ts*` | Vitest/Testing Library tests (`applications.test.ts`, `LiveApplication.test.tsx`, `LiveApplications.test.tsx`, `LiveRequisitions.test.tsx`, `mockup.test.ts`, etc.) |

From `frontend/`: `pnpm install` if needed, `pnpm dev --host 127.0.0.1 --port 5173 --strictPort`, `pnpm test`, `pnpm lint`, `pnpm build`. Use Node 22/pnpm consistent with CI. Do not run pnpm scripts from repository root. Development server must remain running; a stale browser tab can display cached content after it exits.

Default `VITE_USE_MOCKS=true`. For approved live testing set `VITE_USE_MOCKS=false` and `VITE_API_BASE_URL=http://localhost:8000/v1` (or `/v1` behind same-origin CloudFront routing) in untracked local configuration and restart Vite. Frontend never connects directly to MongoDB. No real credentials are provided by this document. Keep demo default unless explicitly testing live mode with synthetic accounts.

Routes: `/`, `/jobs/:id`, `/jobs/:id/apply`, `/staff/login`, `/staff`, `/staff/jobs`, `/staff/jobs/new`, demo `/staff/jobs/:id/edit`, `/staff/applications`, `/staff/applications/:id`, `/interviews`, `/interviews/:id/scorecard`. Live unsupported routes retain pending messages. API client uses `/auth/login`, `/auth/me`, `/requisitions`, `/requisitions/{id}/publish`, `/jobs`, `/jobs/{id}`, `/applications`, `/applications/{id}`, `/applications/{id}/assessment`, `/applications/{id}/resume-upload-initiation`, and `/applications/{id}/resume-upload-completion`.

## Evidence and known limitations

- Local frontend checks on 15 November 2026 (`feature/w6-live-applications-assessment` reconciled with `origin/main` `c5cb9ea`): **84 tests across 11 test files PASS** (`applications.test.ts`: 13/13, `LiveApplication.test.tsx`: 8/8, `LiveApplications.test.tsx`: 7/7), ESLint **PASS**, TypeScript (`tsc -b`) and Vite production build **PASS**, `git diff --check` **PASS**.
- Contract tests cover login/rejected password clearing, pagination, 401 logout, local manager denial, server 403, 422 input retention, draft reset, publish/refetch, candidate application creation, WebCrypto SHA-256 + presigned PUT upload + completion, `412` lost-PUT recovery, `403` expired-PUT renewal, `422` rejected-PDF replacement and same-name replacement recovery, in-flight upload lock (`disabled={busy}`), live staff application multi-page `next_cursor` pagination and server-side `job_id`/`state` query filtering, `hiring_manager` public `/jobs` fallback, live candidate profile & completed advisory assessment rendering, `uncertain`/`failed` diagnostic rendering without `fit_rating`, cancellation, and zero browser storage writes.
- Backend `GET /v1/applications` `cursor`, `job_id`, and `state` implementation remains tracked under `#86` / PR `#138`; mocked frontend checks do not claim live browser/backend/AWS acceptance.
- HTTP cancellation cannot guarantee server rollback. UI warns to inspect list before retrying uncertain mutations. Late/stale-session responses are discarded.

## Maintain this handoff

Update this file and the current personal weekly report at meaningful handoffs: verification date, branch/head, Issue/PR/review/CI evidence, completed behavior, open owners and next actions. Preserve historical reports; append dated corrections instead of rewriting past approvals. Keep mockup and UI Spec Lite synchronized before design review when visible flow changes; API-only internal changes need not redraw screens. Do not let a PDF silently become the authoritative source; Markdown remains the editable source.

Agent bootstrap prompt: “Read AGENTS.md and docs/frontend/FRONTEND_HANDOFF.md, inspect current Git/PR status within my authorization, and summarize the next scoped frontend action and blockers before editing. I am Barkın, frontend owner. Preserve others' work; do not merge, push, message others, or change contracts without the required authorization.”
