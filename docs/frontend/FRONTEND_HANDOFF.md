# Frontend handoff — HireTrack

Verified snapshot: **1 November 2026**, Europe/Istanbul. Owner: **Barkın Yılmaz**. This is a continuation map, not an acceptance certificate or permission to perform remote actions. Recheck GitHub and Git before acting; facts below can become stale.

## Start here

1. Read root `AGENTS.md`, `CONTRIBUTING.md` and applicable directory instructions. If the human supplies different instructions, identify the conflict and follow instruction priority; do not silently invent a team decision.
2. Inspect `git status --short`, current branch, recent commits and diffs. Preserve uncommitted work. Fetch only with authorization; compare against verified current main.
3. Read [personnel plan](../PERSONEL_PLAN.md), current [weekly plan](../reports/weekly_plan/WEEK_04_PLAN.md), [backlog](../reports/backlog/WEEK_04_BACKLOG.md), [decision queue](../decisions.md), [Week 4 report](../reports/barkin/WEEK_04_REPORT.md), and the Issue/PR for the selected task.
4. For behavior consult [requirements](../REQUIREMENTS.md), [use cases](../requirements/USE_CASES.md), [OpenAPI](../../api/openapi.yaml), [integration guide](FRONTEND_API_INTEGRATION.md), [UI Spec Lite](UI_SPEC_LITE.md). For delivery use [syllabus](../CMPE331/syllabus.md) and [charter](../CMPE331/CHARTER.md).
5. State the smallest scoped next action. Do not restart the project, merge unrelated branches, close an Issue based on code alone, or treat this document as authorization.

## Human owner and collaboration

- Barkın owns frontend: candidate portal, staff navigation, forms, recruiter/interviewer views, client state and UI integration. The human communicates in Turkish; code/design documents and default interface are English, with Turkish UI support.
- Style: simple, understandable, functional, restrained teal/light cards; preserve the existing design and reusable components. Employer-authored job content is not automatically translated.
- Efe: PM/backend/data and API; Oğuzhan: workflow/assignment contracts; Kaan: AI/PDF; Umut: QA; Emirhan: DevOps/security/staging/Project. Do not declare their work complete or change their contracts without agreement.
- User prefers autonomous progress within scope, concise updates and concrete results. Do not repeatedly ask for permission already given. However current repository instructions require task authorization for commit/push/PR/merge classes; past permission does not authorize a future main merge or messages to teammates.
- GitHub Flow is recorded in current repo: small task branch from main, focused PR, independent human review and passing checks. Old personal branches remain; do not delete/migrate them. Supplied older guide still describes weekly personal branch syncing; flag this distinction if it affects the next task.

## Non-negotiable product boundary

HireTrack is an AI-assisted ATS. AI supports human review; it never hires, rejects, offers, changes pipeline stages, or determines an employment outcome. Candidates must not see AI scores. Staff see uncertainty, processing failure and advisory labels. Server RBAC is mandatory; client route guards are only UX.

Use fictional data only. No resumes, personal candidate data, passwords, tokens, `.env`, raw prompts/responses or secret values in Git, reports or screenshots. Tokens and drafts are memory-only. Do not read local secrets merely to complete a handoff.

## Repository and branch snapshot

Workspace used: `C:\HireTrackV1\HireTrack`; remote `https://github.com/bufubro-1/HireTrack`.

- Verified origin/main: `57c334ddd9755aa7754075255e0c214da767aae3`.
- Active branch: `feature/30-frontend-auth-requisitions` (Issue #30 / W4-03).
- Implementation `b15be0b`, review record `4731434`; handoff documentation is a later commit on this same branch. Resolve current HEAD rather than assuming the snapshot SHA is the latest.
- [PR #51](https://github.com/bufubro-1/HireTrack/pull/51): open, not merged, not draft at verification. Review requested from Efe `bufubro-1` and Umut `umuterginkaya`; reviews list empty. [CI at 4731434](https://github.com/bufubro-1/HireTrack/actions/runs/41340797759) has successful frontend test/lint/build and backend-foundation jobs. This does not cover later commits automatically.
- [PR #35](https://github.com/bufubro-1/HireTrack/pull/35): open **draft**, `feature/31-auth-requisitions-slice`, head `45c4134`; reviews list empty. It contains proposed backend auth/requisition code AND an overlapping inline frontend implementation. It is a dependency, not part of this branch.
- Main backend currently has health/system routes and AI/PDF prototypes, **not** auth/requisition endpoints. A green frontend contract test is not a working API or database.
- More remote branches now represent task work, docs and Dependabot proposals. Do not merge them all to “update the project.”

## What exists

| Area | Implementation / boundary |
|---|---|
| Candidate | Published jobs, filters, details, contact/PDF selection, review/edit/demo completion. Demo does not upload, parse, submit or persist a resume. |
| Demo recruiter | Overview, applications/filtering, candidate/advisory assessment details, demo draft edit/publish/close. Independent fictional records; not linked to candidate form. |
| Demo interviewer | Assigned interviews, local written feedback, review/edit/completion. No real submission, ratings or stage transition. Criterion names/scale await shared agreement. |
| Live-mode preparation (#51) | Login/profile verification, role/session gates, protected requisition list, create draft, publish, EN/TR loading/empty/error/denied states. Axios contract tests only; live edit/close omitted because backend slice lacks them. |
| Design | Separate static English 15-screen prototype and seven-section UI Spec Lite. Includes future proposed flows beyond implemented React. Updated login/job-management states and narrow-screen fix. |

## Code map and local commands

Frontend stack: React 19, TypeScript, Vite, Tailwind/CSS, Zustand, Axios, React Router and Lucide. No new dependencies were added for Week 4.

| Path under `frontend/` | Responsibility |
|---|---|
| `src/App.tsx`, `i18n.ts` | Public routes/header/language |
| `src/auth.ts`, `SessionGate.tsx`, `Staff.tsx` | Login, memory session, expiry, persona navigation and staff routes |
| `src/jobs.ts`, `Application.tsx`, `JobManagement.tsx` | Public jobs/demo store, candidate form, shared validated job form/demo management |
| `src/requisitions.ts`, `LiveRequisitions.tsx` | Protected API client/list/create/publish; no server implementation |
| `src/components/ui.tsx` | Shared buttons, fields, panels, notices, badges, steps and state messages |
| `src/Interviews.tsx`, `CandidateDetail.tsx`, `demo-applications.ts` | Assigned-interviewer and advisory-detail demos |
| `public/mockups/` | Separate static English prototype, served at `/mockups/index.html` |
| `src/*.test.ts*` | Vitest/Testing Library tests; `LiveRequisitions.test.tsx` and `mockup.test.ts` cover latest changes |

From `frontend/`: `pnpm install` if needed, `pnpm dev --host 127.0.0.1 --port 5173 --strictPort`, `pnpm test`, `pnpm lint`, `pnpm build`. Use Node 22/pnpm consistent with CI. Do not run pnpm scripts from repository root. Development server must remain running; a stale browser tab can display cached content after it exits.

Default `VITE_USE_MOCKS=true`. For approved live testing set `VITE_USE_MOCKS=false` and `VITE_API_BASE_URL=http://localhost:8000/v1` in untracked local configuration and restart Vite. Frontend never connects directly to MongoDB. No real credentials are provided by this document. Keep demo default unless explicitly testing live mode with synthetic accounts.

Routes: `/`, `/jobs/:id`, `/staff/login`, `/staff`, `/staff/jobs`, `/staff/jobs/new`, demo `/staff/jobs/:id/edit`, `/staff/applications`, `/staff/applications/:id`, `/interviews`, `/interviews/:id/scorecard`. Live unsupported routes retain pending messages. API client uses `/auth/login`, `/auth/me`, `/requisitions`, `/requisitions/{id}/publish`; public list uses `/jobs`.

## Evidence and known limitations

- Local final code checks on 1 November: **56 tests, 8 files**, lint PASS, TypeScript/Vite build PASS, diff whitespace PASS. Baseline was 44 tests. No fresh backend, MongoDB or end-to-end result was produced by this frontend task.
- Contract tests cover login/rejected password clearing, pagination, 401 logout, local manager denial, server 403, 422 input retention, draft reset, publish/refetch, retry/empty/TR, cancellation and no browser storage. Mockup test covers auth and separate draft/publication states.
- Browser: English mockup desktop and narrow layout; Turkish React demo job management at 390px. Fixed mockup document-width overflow (580px before; 375px after at 390px viewport, scrollbar excluded). **Live API-only screens still need browser review** with backend ready. Not a full accessibility audit.
- HTTP cancellation cannot guarantee server rollback. UI warns to inspect list before retrying uncertain mutations. No automatic mutation retry. Late/stale-session responses are discarded.
- AI audit/privacy, manager scope, scorecard rubric, upload security/retention and staging decisions remain with their owners. Do not infer approval from prototypes or merged historical branches.

## Exact next actions and review gates

1. Recheck #51 CI/reviews and #35 head/status. Fix actionable feedback on this branch; do not fabricate independent human approval.
2. Coordinate overlap with Efe: #35 adds inline `LiveRequisitions` in `Staff.tsx`; #51 extracts it to its own component/client and reuses `JobForm`. Preserve **one** coherent implementation and review the final combined diff. Do not blindly merge/cherry-pick all #35 files; backend/CI ownership remains Efe's.
3. With approved synthetic backend/account, validate login → draft → publish → public visibility, wrong role, revoked/expired session and EN/TR desktop/narrow live UI with Umut. Record actual command/run/head and failures. Main alone cannot run this yet.
4. Efe/Umut human review; Emirhan Project/CI/staging evidence. Only then request explicit main merge authorization. #30 remains open until its acceptance criteria are met.
5. Current UI Spec Lite PDF is a **draft export** of the Markdown, not final teacher acceptance. Regenerate after approved UI changes; human handles Learn/course submission. Next course milestones: design 15 November, test report 22 November, code 30 November; recheck syllabus.

## Maintain this handoff

Update this file and the current personal weekly report at meaningful handoffs: verification date, branch/head, Issue/PR/review/CI evidence, completed behavior, open owners and next actions. Preserve historical reports; append dated corrections instead of rewriting past approvals. Keep mockup and UI Spec Lite synchronized before design review when visible flow changes; API-only internal changes need not redraw screens. Do not let a PDF silently become the authoritative source; Markdown remains the editable source.

Agent bootstrap prompt: “Read AGENTS.md and docs/frontend/FRONTEND_HANDOFF.md, inspect current Git/PR status within my authorization, and summarize the next scoped frontend action and blockers before editing. I am Barkın, frontend owner. Preserve others' work; do not merge, push, message others, or change contracts without the required authorization.”
