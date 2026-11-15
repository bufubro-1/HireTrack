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

- Verified `origin/main`: `ebbe695` (includes merged Week 5 upload UI/recovery `#56`/`#82`/`#83`, DEL-04 workflow/scorecards backend `#109`, candidate own-status backend `#115`, admin bootstrap `#132`, and S3/SES runtime modules).
- Week 5/6 live applications & assessment PR: [PR #63](https://github.com/bufubro-1/HireTrack/pull/63) (`feature/w6-live-applications-assessment` at `e25f22c`, aligned with `#86` / [PR #138](https://github.com/bufubro-1/HireTrack/pull/138) server-side `job_id`/`state` filters and `cursor` pagination).
- Active DEL-04 frontend PR: [PR #111](https://github.com/bufubro-1/HireTrack/pull/111) (`feature/del04-frontend-workflow-scorecards`, reconciled with `origin/main` `ebbe695` and PR #63 `e25f22c`), implementing Issues `#93` (live pipeline transitions, responsible hiring manager assignment, interviewer assignment) and `#94` (live interviewer workspace and versioned 4-criterion scorecards, including `superseded` metadata and session-scoped reopen suppression across remounts/reloads).
- Parallel follow-up branches (separate PRs): `feature/95-candidate-own-status` ([PR #117](https://github.com/bufubro-1/HireTrack/pull/117)), and `feature/96-admin-user-role-management` ([PR #118](https://github.com/bufubro-1/HireTrack/pull/118)). When merging `#118` with `#63`/`#111`, reconcile `Staff.tsx` so both live application/workflow routes and administrator user/role management routes stay active.

## What exists

| Area | Implementation / boundary |
|---|---|
| Candidate | Published jobs, filters, details, contact/PDF selection, review/edit/demo completion in demo mode; live mode (`VITE_USE_MOCKS=false`) fetches published role detail via `GET /v1/jobs/{id}` and submits applications + presigned PDF uploads via `POST /v1/applications`, `POST /v1/applications/{id}/resume-upload-initiation`, `PUT upload_url`, and `POST /v1/applications/{id}/resume-upload-completion` (preserving grants across `412`/`403`/`422` recovery and replacement of `422`-rejected PDFs once active mutations settle, with `disabled={busy}` during in-flight uploads). |
| Demo recruiter & interviewer | Demo overview, applications/filtering, candidate/advisory assessment details, demo draft edit/publish/close, and demo interviewer feedback. Independent fictional records; not linked to live backend. |
| Live-mode staff & interviewer (#51, #56, W6 / #63, #93, #94) | Login/profile verification, role/session gates, protected requisition list/create/publish + recruiter responsible-manager assignment (`LiveRequisitions.tsx`), live candidate application & PDF upload (`Application.tsx`, `applications.ts`), live staff application list (`/staff/applications`, cursor pagination + server-side `job_id`/`state` filters aligned with `#86`/PR `#138`), candidate profile & AI-assisted assessment detail + human pipeline transitions + interviewer assignment + scorecard review/reopen (`/staff/applications/:id` in `LiveApplications.tsx`, with `superseded` list metadata and session-scoped reopen suppression across remounts/reloads), and live interviewer workspace & versioned 4-criterion scorecard draft/submit (`/interviews` and `/interviews/:id/scorecard` in `Interviews.tsx`). |
| Design | Separate static English 15-screen prototype and seven-section UI Spec Lite. |

## Code map and local commands

Frontend stack: React 19, TypeScript, Vite, Tailwind/CSS, Zustand, Axios, React Router and Lucide.

| Path under `frontend/` | Responsibility |
|---|---|
| `src/App.tsx`, `i18n.ts` | Public routes/header/language |
| `src/auth.ts`, `SessionGate.tsx`, `Staff.tsx` | Login, memory session, expiry, persona navigation and staff routes |
| `src/jobs.ts`, `Application.tsx`, `application-copy.ts`, `JobManagement.tsx` | Public jobs/demo store, candidate form (demo + live API mode), shared validated job form/demo management |
| `src/requisitions.ts`, `LiveRequisitions.tsx` | Protected API client/list/create/publish for job requisitions and recruiter responsible-manager assignments |
| `src/applications.ts`, `LiveApplications.tsx` | Candidate application + signed PDF upload client (`412`/`403`/`422` recovery), staff application list (cursor + server-side `job_id`/`state` filters), candidate detail, structured profile, advisory AI assessment, human pipeline transitions, interviewer assignment, and scorecard review/reopen |
| `src/Interviews.tsx` | Demo and live assigned-interviewer workspace and versioned 4-criterion scorecard editor |
| `src/components/ui.tsx` | Shared buttons, fields, panels, notices, badges, steps and state messages |
| `src/CandidateDetail.tsx`, `demo-applications.ts` | Demo advisory-detail views and synthetic demo fixtures |
| `public/mockups/` | Separate static English prototype, served at `/mockups/index.html` |
| `src/*.test.ts*` | Vitest/Testing Library tests (`applications.test.ts`, `LiveApplication.test.tsx`, `LiveApplications.test.tsx`, `LiveInterviews.test.tsx`, `LiveRequisitions.test.tsx`, `mockup.test.ts`, etc.) |

From `frontend/`: `pnpm install` if needed, `pnpm dev --host 127.0.0.1 --port 5173 --strictPort`, `pnpm test`, `pnpm lint`, `pnpm build`. Use Node 22/pnpm consistent with CI. Do not run pnpm scripts from repository root. Development server must remain running; a stale browser tab can display cached content after it exits.

Default `VITE_USE_MOCKS=true`. For approved live testing set `VITE_USE_MOCKS=false` and `VITE_API_BASE_URL=http://localhost:8000/v1` (or `/v1` behind same-origin CloudFront routing) in untracked local configuration and restart Vite. Frontend never connects directly to MongoDB. No real credentials are provided by this document. Keep demo default unless explicitly testing live mode with synthetic accounts.

Routes: `/`, `/jobs/:id`, `/jobs/:id/apply`, `/staff/login`, `/staff`, `/staff/jobs`, `/staff/jobs/new`, demo `/staff/jobs/:id/edit`, `/staff/applications`, `/staff/applications/:id`, `/interviews`, `/interviews/:id/scorecard`. API client uses `/auth/login`, `/auth/me`, `/requisitions`, `/requisitions/{id}/publish`, `/requisitions/{id}/responsible-managers`, `/jobs`, `/jobs/{id}`, `/applications`, `/applications/{id}`, `/applications/{id}/assessment`, `/applications/{id}/transitions`, `/applications/{id}/interviewers`, `/applications/{id}/scorecards`, `/applications/{id}/scorecards/{card_id}`, `/applications/{id}/scorecards/{card_id}/submit`, `/applications/{id}/scorecards/{card_id}/reopen`, `/applications/{id}/resume-upload-initiation`, and `/applications/{id}/resume-upload-completion`.

## Evidence and known limitations

- Local final code checks on 15 November 2026 (`feature/del04-frontend-workflow-scorecards` reconciled with `origin/main` `ebbe695` and PR #63 `e25f22c`): Vitest (`12` test files), ESLint, TypeScript (`tsc -b`), Vite production build, Python `py_compile`, and `git diff --check` verified before pushing PR #111 updates. See [Week 6 report](../reports/barkin/WEEK_06_REPORT.md) for exact command results and pending integration items.
- All workflow mutations (`POST /transitions`, `PUT /responsible-managers`, `PUT /interviewers`, `POST/PATCH/submit/reopen /scorecards`) send a UUID `operation_id` and `expected_revision`, freeze the full pending mutation payload across unrelated panel reads, retain the identical `operation_id` on `503`/network retry for safe actor-bound replay, reconcile current authorized state via `GET` after replay, and clear the operation while prompting state reload on `409` conflict.
- Recruiter scorecard lists read optional server `superseded` metadata (computed from all `_scorecards` while hiding private interviewer draft criteria) plus session-scoped reopen receipts so superseded submitted versions cannot be reopened again even after navigating away/returning or reloading.
- Backend `GET /v1/applications` `cursor`, `job_id`, and `state` implementation remains tracked under `#86` / PR `#138`; live browser/MongoDB/cloud acceptance across `#86`, `#92`–`#96`, and `#106` remains open.

## Maintain this handoff

Update this file and the current personal weekly report at meaningful handoffs: verification date, branch/head, Issue/PR/review/CI evidence, completed behavior, open owners and next actions. Preserve historical reports; append dated corrections instead of rewriting past approvals. Keep mockup and UI Spec Lite synchronized before design review when visible flow changes; API-only internal changes need not redraw screens. Do not let a PDF silently become the authoritative source; Markdown remains the editable source.

Agent bootstrap prompt: “Read AGENTS.md and docs/frontend/FRONTEND_HANDOFF.md, inspect current Git/PR status within my authorization, and summarize the next scoped frontend action and blockers before editing. I am Barkın, frontend owner. Preserve others' work; do not merge, push, message others, or change contracts without the required authorization.”
