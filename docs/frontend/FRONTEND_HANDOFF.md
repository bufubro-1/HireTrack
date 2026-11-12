# Frontend handoff — HireTrack

Verified snapshot: **12 November 2026**, Europe/Istanbul. Owner: **Barkın Yılmaz**. This is a continuation map, not an acceptance certificate or permission to perform remote actions. Recheck GitHub and Git before acting; facts below can become stale.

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

## Non-negotiable product boundary

HireTrack is an AI-assisted ATS. AI supports human review; it never hires, rejects, offers, changes pipeline stages, or determines an employment outcome. Candidates must not see AI scores. Staff see uncertainty, processing failure and advisory labels. Server RBAC is mandatory; client route guards are only UX.

Use fictional data only. No resumes, personal candidate data, passwords, tokens, `.env`, raw prompts/responses or secret values in Git, reports or screenshots. Tokens and drafts are memory-only. Do not read local secrets merely to complete a handoff.

## Repository and branch snapshot

Workspace used: `C:\HireTrackV1\HireTrack`; remote `https://github.com/bufubro-1/HireTrack`.

- Verified `origin/main`: `b6db386` (includes merged PR #55, PR #57, PR #58, PR #65, PR #66, PR #67).
- Week 5/6 live applications & assessment PR: [PR #63](https://github.com/bufubro-1/HireTrack/pull/63) (`origin/feature/w6-live-applications-assessment` at `b7e55a1`).
- DEL-04 backend PR: [PR #109](https://github.com/bufubro-1/HireTrack/pull/109) (`origin/feature/DEL-04-human-workflow` at `e91eac3`).
- Active DEL-04 frontend branch: `feature/del04-frontend-workflow-scorecards` (based on `b7e55a1`), implementing Issues `#93` (live pipeline transitions, responsible hiring manager assignment, interviewer assignment) and `#94` (live interviewer workspace and versioned 4-criterion scorecards).

## What exists

| Area | Implementation / boundary |
|---|---|
| Candidate | Published jobs, filters, details, contact/PDF selection, review/edit/demo completion in demo mode; live mode (`VITE_USE_MOCKS=false`) fetches published role detail via `GET /v1/jobs/{id}` and submits applications + presigned PDF uploads via `POST /v1/applications`, `POST /v1/applications/{id}/resume-upload-initiation`, `PUT upload_url`, and `POST /v1/applications/{id}/resume-upload-completion`. |
| Demo recruiter & interviewer | Demo overview, applications/filtering, candidate/advisory assessment details, demo draft edit/publish/close, and demo interviewer feedback. Independent fictional records; not linked to live backend. |
| Live-mode staff & interviewer (#51, W5, W6, #93, #94) | Login/profile verification, role/session gates, protected requisition list/create/publish + recruiter responsible-manager assignment (`LiveRequisitions.tsx`), live candidate application & PDF upload (`Application.tsx`, `applications.ts`), live staff application list (`/staff/applications`), candidate profile & AI-assisted assessment detail + human pipeline transitions + interviewer assignment + scorecard review/reopen (`/staff/applications/:id` in `LiveApplications.tsx`), and live interviewer workspace & versioned 4-criterion scorecard draft/submit (`/interviews` and `/interviews/:id/scorecard` in `Interviews.tsx`). |
| Design | Separate static English 15-screen prototype and seven-section UI Spec Lite. |

## Code map and local commands

Frontend stack: React 19, TypeScript, Vite, Tailwind/CSS, Zustand, Axios, React Router and Lucide.

| Path under `frontend/` | Responsibility |
|---|---|
| `src/App.tsx`, `i18n.ts` | Public routes/header/language |
| `src/auth.ts`, `SessionGate.tsx`, `Staff.tsx` | Login, memory session, expiry, persona navigation and staff routes |
| `src/jobs.ts`, `Application.tsx`, `application-copy.ts`, `JobManagement.tsx` | Public jobs/demo store, candidate form (demo + live API mode), shared validated job form/demo management |
| `src/requisitions.ts`, `LiveRequisitions.tsx` | Protected API client/list/create/publish for job requisitions and recruiter responsible-manager assignments |
| `src/applications.ts`, `LiveApplications.tsx` | Candidate application + signed PDF upload client, staff application list, candidate detail, structured profile, advisory AI assessment, human pipeline transitions, interviewer assignment, and scorecard review/reopen |
| `src/Interviews.tsx` | Demo and live assigned-interviewer workspace and versioned 4-criterion scorecard editor |
| `src/components/ui.tsx` | Shared buttons, fields, panels, notices, badges, steps and state messages |
| `src/CandidateDetail.tsx`, `demo-applications.ts` | Demo advisory-detail views and synthetic demo fixtures |
| `public/mockups/` | Separate static English prototype, served at `/mockups/index.html` |
| `src/*.test.ts*` | Vitest/Testing Library tests (`applications.test.ts`, `LiveApplication.test.tsx`, `LiveApplications.test.tsx`, `LiveInterviews.test.tsx`, `LiveRequisitions.test.tsx`, `mockup.test.ts`, etc.) |

From `frontend/`: `pnpm install` if needed, `pnpm dev --host 127.0.0.1 --port 5173 --strictPort`, `pnpm test`, `pnpm lint`, `pnpm build`. Use Node 22/pnpm consistent with CI. Do not run pnpm scripts from repository root.

## Evidence and known limitations

- Local final code checks on 12 November: **87 tests across 12 test files PASS**, ESLint **PASS**, TypeScript + Vite production build **PASS**, `git diff --check` **PASS**.
- All workflow mutations (`POST /transitions`, `PUT /responsible-managers`, `PUT /interviewers`, `POST/PATCH/submit/reopen /scorecards`) send a UUID `operation_id` and `expected_revision`, retain the identical `operation_id` on `503`/network retry for safe actor-bound replay, and clear the operation while prompting state reload on `409` conflict.
