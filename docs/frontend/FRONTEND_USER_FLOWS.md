# Frontend User Flows and Screen Inventory

**Owner:** Barkın Yılmaz — Frontend Engineer  
**Week:** 1 (5–11 October 2026)  
**Status:** Frontend deliverable prepared; team review pending  
**Scope baseline:** [Charter](../CMPE331/CHARTER.md), [Requirements](../REQUIREMENTS.md), [Analysis](../ANALYSIS.md), [OpenAPI](../../api/openapi.yaml)

## Purpose and principles

This document records the Week 1 frontend user journeys and screen inventory requested in [PERSONEL_PLAN.md](../PERSONEL_PLAN.md). English is the default interface and documentation language; Turkish interface translations are available. Employer-authored job content is not automatically translated. The design prioritizes clear forms, responsive layouts, keyboard access, visible errors, and the least candidate data required by the API contract.

AI provides advisory assessments, qualification gaps, and uncertainty; it never initiates hiring, rejection, or offer decisions. Candidate membership and public internal-user registration are not assumed. Internal accounts are administrator-provisioned. Backend authorization remains authoritative; frontend route and action checks only support the interface.

## User journeys

| User | Journey | Requirements | Current implementation |
|---|---|---|---|
| Candidate | Browse published roles → filter by title/skill/location → view role → enter contact details → select PDF → review details → submit | FR-03–FR-05 | Browsing and local demo form/review. Demo completion clears the draft; no application, upload, or database write occurs. |
| Recruiter | Staff sign in → overview → job openings → create draft → edit qualifications → publish → close | FR-01–FR-02, FR-16 | Demo recruiter session and in-memory job management; published demo roles appear in the candidate portal. Live login client follows the contract but awaits backend integration. |
| Recruiter / hiring manager | Staff sign in → authorized applications → filter by role/stage → review candidate and advisory assessment → explicitly initiate an allowed transition | FR-08–FR-11 | Demo overview and filtered synthetic application table. Candidate detail, assessment, and transitions are planned. Hiring managers cannot create/edit/publish/close jobs. |
| Interviewer | Staff sign in → assigned candidates → structured scorecard → validate → send | FR-12–FR-14 | Planned. Interviewer-only accounts cannot enter the recruiter workspace. |
| Administrator | Staff sign in → internal users/roles → create account or change assignments → review result | FR-17 | Planned. No public signup. |

## Screen inventory

| Screen / route | Audience | Data / actions | States and access | Status |
|---|---|---|---|---|
| Careers `/` | Public | Published role list, title/skill search, location filter | Loading, empty, service failure/retry | Implemented; demo by default |
| Role detail `/jobs/:id` | Public | Description, required/preferred qualifications | Published roles only; unknown/closed/draft role unavailable | Implemented |
| Application `/jobs/:id/apply` | Candidate | Name, email, optional phone, PDF selection, review/edit | Local validation, invalid/empty PDF, demo completion; unavailable in live mode | Demo only |
| Staff sign in `/staff/login` | Internal users | Live email/password or explicitly separate demo entry | Busy, invalid input, authentication/service failure; no public registration | Implemented; backend integration pending |
| Overview `/staff` | Recruiter, relevant hiring manager, administrator | Open roles and application/stage counts | Unauthenticated redirect, role denial, expiry, sign out | Synthetic demo only |
| Openings `/staff/jobs` | Recruiter/admin manage; hiring manager review | Draft/published/closed list, edit/publish/close | Role-specific actions, demo mutation notices | Demo only |
| Create opening `/staff/jobs/new` | Recruiter/admin | Title, description, location, employment, qualifications | API-aligned field validation; cancel | Demo only |
| Edit opening `/staff/jobs/:id/edit` | Recruiter/admin | Same fields, current values | Missing role, permission denial; saving retains publication state | Demo only |
| Applications `/staff/applications` | Recruiter, relevant hiring manager, administrator | Role and pipeline-stage filters | Empty filtered result; synthetic candidates | Demo only |
| Candidate / assessment detail | Authorized internal users | Candidate profile, fit/gaps, uncertainty, processing/audit references | Pending/processing/completed/failed/uncertain; no automatic decisions | Planned; route TBD |
| Pipeline board | Authorized human decision makers | Applied, Screened, Technical Interview, Offer, Rejected | Backend validates permissions and transitions; failure restores UI state | Planned; route TBD |
| Assigned interviews / scorecards | Assigned interviewer; authorized reviewers | Ratings and written feedback, reviewer identity/time | Assignment scope, validation errors | Planned; contract extension needed |
| Users and roles | Administrator | Account creation and role assignments | Administrator-only, audited backend operations | Planned; route TBD |

## API dependencies and unresolved decisions

- Browse: `GET /jobs` and `GET /jobs/{job_id}`. The current client loads all list pages and resolves details from that collection.
- Staff authentication: `POST /auth/login`, `GET /auth/me`. Token stays in memory; logout and expiry remove access. Live protected data requests and 401 handling must be added with each protected integration.
- Requisition management: `GET/POST /requisitions`, `PATCH /requisitions/{id}`, publish/close operations. Current edits are demo mutations only.
- Applications: `POST /applications` and resume upload initiation. Candidate access/ownership, PDF size limit R-01, upload completion/finalization, and recovery after partial failure need team agreement before live submission.
- Candidate assessment and audit: endpoints exist in the specification; backend implementation and UI are pending.
- Scorecard assignments and submission: detailed endpoint contracts are not yet in the Week 1 OpenAPI.
- Fit-score ranking is a proposed enhancement, not an approved baseline sorting requirement. Do not invent scores or treat failed/uncertain assessments as low-fit candidates.

## Demo and delivery evidence

All candidate records are fictional. Application form data is never sent or persisted. Requisition edits exist only in Zustand memory, appear in the public demo when published, and reset on reload/sign out/new demo session. No live job mutation endpoint is called. Demo changes are blocked when `VITE_USE_MOCKS=false`.

Implementation and setup: [frontend/README.md](../../frontend/README.md). Automated evidence: [portal tests](../../frontend/src/App.test.tsx), [application tests](../../frontend/src/Application.test.tsx), [staff tests](../../frontend/src/Staff.test.tsx), [authentication tests](../../frontend/src/auth.test.ts), and [job management tests](../../frontend/src/JobManagement.test.tsx). Run `pnpm test`, `pnpm lint`, and `pnpm build` in `frontend`.

This document records frontend work, not Product Owner approval or completion of backend/AI/cloud work. Week 2 UI designs and later production integrations remain separate deliverables.

**Week 2 follow-up (13 October 2026):** English candidate, recruiter, and interviewer mockup layouts and frontend navigation model are available in [MOCKUP_BRIEF.md](MOCKUP_BRIEF.md). These are design proposals, not live endpoints or approved workflow contracts. Team review and Project acceptance evidence remain pending.

**Owner review follow-up (16 October 2026):** Barkın reviewed and accepted the three personas' current mockup layouts. The [Week 2 frontend delivery summary](../reports/barkin/WEEK_02_BARKIN.md) records 15 navigation views, validation evidence, carried-over inventory coverage, and open team decisions. Formal review and Project acceptance remain pending; the historical Week 1 closure is preserved.
