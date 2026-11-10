# HireTrack — Week 2 Frontend Delivery Summary

**Owner:** Barkın Yılmaz — Frontend Engineer  
**Period:** 12–18 October 2026  
**Evidence cut-off:** 16 October 2026  
**Branch:** `barkin_feat`  
**Status:** Design package prepared and reviewed by the frontend owner; formal team review and Project acceptance pending

## Weekly outcome

The [personnel plan](../../PERSONEL_PLAN.md) assigns Barkın the design of candidate, recruiter, and interviewer screen flows. The carried-over Week 1 task is an explicit user-flow and screen inventory covering those three experiences.

The package contains an English interactive mockup with **15 navigation views**, a content/design reference, requirement mapping, a frontend navigation diagram, and automated checks. Barkın reviewed the candidate, recruiter, and interviewer layouts in this chat and confirmed that their current simple design is suitable. This is owner acceptance of the prototype layout, not approval of backend contracts, course grading, deployment, or final team acceptance.

## Deliverables and acceptance evidence

| Work item | Output / evidence | Status at cut-off |
|---|---|---|
| W2-B01 — Close carried-over screen inventory | [User flows and screen inventory](../../frontend/FRONTEND_USER_FLOWS.md); candidate/recruiter/interviewer coverage and requirements | Output prepared; historical Week 1 closure preserved |
| W2-B02 — Candidate mockup | Open roles → role detail → contact/PDF → separate review → confirmation; field/submission/upload failure layouts | Frontend owner reviewed |
| W2-B03 — Recruiter mockup | Overview, openings, application filters/count/empty state, per-candidate AI detail, human transition review | Frontend owner reviewed |
| W2-B04 — Interviewer mockup | Assigned/empty/denied states, scorecard, submitted/error/assignment/stage states, separate result, authorized recruiter review | Frontend owner reviewed |
| W2-B05 — Content and consistency reference | [Mockup brief](../../frontend/MOCKUP_BRIEF.md); FR/UC mapping, navigation model, role boundaries, unresolved API decisions | Prepared; model source rendering and team review remain open |
| W2-B06 — Technical evidence | 36 passing frontend tests; lint/build passed; browser inspection of key candidate/recruiter/interviewer layouts | Checks passed on 16 October; see validation below |
| W2-B07 — Formal review and tracking | PR into main, human team review, Project item/evidence | Pending; GitHub connector previously returned 404 and no successful Project update is recorded |
| W2-B08 — Instructor UI Spec Lite format | [English screen specification](../../frontend/UI_SPEC_LITE.md): application metadata and 15 screens with all seven prescribed sections | Prepared after guide comparison; visual owner acceptance does not imply separate team acceptance of this document |

## Open the mockup

From `frontend`, run `pnpm dev` and open **http://127.0.0.1:5173/mockups/index.html**. The [HTML entry](../../../frontend/public/mockups/index.html), [CSS](../../../frontend/public/mockups/mockup.css), and [JavaScript](../../../frontend/public/mockups/mockup.js) can also be opened together locally. All visible prototype copy is English. The existing product's English/Turkish behavior is unchanged.

Suggested review walkthrough:

1. Open roles → Role detail → Application → Review application → Submission result.
2. Applications → Sample Candidate B (Uncertain) or D (Failed) → Pipeline review. Inspect allowed targets without moving cards.
3. Assigned interviews → Scorecard → Scorecard result → Recruiter scorecard review. Inspect assignment/stage denial and submission-error states.

State selectors expose illustrative edge cases. They are design-review controls, not product role selectors or a working authentication mechanism.

## Scope and human-control boundaries

- Candidate records, contact information, dates, fit-rating illustrations, and scorecards are fictional. No resume is accessed and no data is sent, persisted, or stored in browser storage by the prototype.
- Candidate entry, review, and confirmation use fixed examples; typed inputs are not transferred between screens. Scorecard text remains in the current page while error states are inspected, but navigation/reload discards it.
- AI is advisory. Processing failure/uncertainty does not reject an applicant, imply a low fit rating, or delete the application. Candidates do not see internal AI scores, prompts, gaps, or anomalies.
- Pipeline review is a non-mutating layout for authorized human actions. It creates no hiring decision, transition, notification, or audit event.
- Scorecards provide evidence and leave the application stage unchanged. No numerical rubric, aggregate, hiring threshold, or correction policy is finalized by this design.
- Live database writes, uploads, authentication verification, staff data integration, and backend RBAC remain implementation work. This package does not claim production readiness.

## Validation evidence

The last full technical run on **16 October 2026**, before this documentation-only summary, passed:

| Command, run in `frontend` | Result | Evidence scope |
|---|---|---|
| `pnpm test` | **36 passed**, 6 files | Includes **12 prototype tests** plus 24 existing frontend tests |
| `pnpm lint` | **Passed** | ESLint |
| `pnpm build` | **Passed** | TypeScript and Vite production build |

The [prototype tests](../../../frontend/src/mockup.test.ts) cover screen fragments, step separation, per-candidate context, filtering/empty reset, AI uncertainty without a rating, allowed transition previews without mutations, interviewer assignment/stage locking, feedback retention in error-state inspection, and absence of network/storage side effects. Application, staff, auth, and job-management tests provide regression coverage for the existing demo frontend. These are not evidence of working backend endpoints.

Visual inspection covered candidate/AI detail, application review, the recruiter list, and interviewer scorecard. The Mermaid navigation model remains source-only; independent rendering has not been verified. No new claim is made about backend tests, BDD completion, SonarCloud, performance, staging, or deployment. Documentation links are checked separately for this summary.

## Commit evidence

| Commit | Contribution |
|---|---|
| `140a802` | English mockup, design reference, initial interviewer flows |
| `97d7fe4` | Subsequent scope/header clarification retained from the remote branch |
| `ec04407` | Separate candidate application, review, and confirmation states |
| `5d6d0d3` | Recruiter candidate identity/filter and pipeline-review refinements |
| `5c946cd` | Interviewer assignment, scorecard/result, unresolved-rubric placeholders, and tests |

## Open decisions and next owners

| Topic | Owner / required follow-up | Frontend treatment now |
|---|---|---|
| Scorecard criteria, scale, required ratings, revision/retry policy | Efe / Oğuzhan; then QA alignment | Criterion/rating placeholders; no invented 1–5 scale |
| Manager/admin assignment and scorecard-review scope | Efe / Oğuzhan | Scope conflict recorded, no new administrator grant |
| PDF limits, upload ownership/finalization, partial-failure recovery | Kaan / Efe / Emirhan | Candidate selection and recovery layouts only; do not silently settle divergent documents |
| AI processing fields and proposed scoring implementation | Kaan / Efe | Clearly synthetic rating and state examples; no AI ranking requirement assumed |
| Project task/evidence linkage | Emirhan, current Project owner | No Project mutation claimed; owner handoff still needed |
| Formal mockup/team review and main merge | Frontend owner / team reviewer | Review this branch through a PR; do not treat chat layout feedback as the course review |

The historical [Week 1 closure](../closure/WEEK_01_CLOSURE_REPORT.md) is not rewritten. Its missing-flow finding is addressed by the linked inventory and this mockup package; formal task closure still requires the acceptance evidence in the personnel plan.

## Review handoff

**Suggested PR title:** `docs(frontend): complete Week 2 English mockup and design evidence`

**Reviewer checklist:** Walk the three personas; verify FR/UC mapping against the [requirements](../../REQUIREMENTS.md), [use cases](../../requirements/USE_CASES.md), [analysis](../../ANALYSIS.md), and [API contract](../../../api/openapi.yaml); identify mockup proposals separately from agreed contracts; confirm uncertainty, assignment scope, and human-control behavior; attach Project acceptance evidence when accessible.

The instructor's supplied email set the team's analysis PR deadline to **14 October** and approved-PDF submission to **18 October**. It asked the team to begin frontend mockups, without requiring them in the analysis submission. This summary does not claim that either external submission or reviewer assignment occurred. PDF conversion and Learn submission remain the human owner's responsibility. No backend migration, secret change, or deployment is included.

**Instructor-format follow-up — 16 October 2026:** The subsequently supplied UI Spec Lite guide exposed a missing structured Markdown artifact. The new [UI_SPEC_LITE.md](../../frontend/UI_SPEC_LITE.md) adds it without rebuilding the visual prototype. Its application metadata, seven-section screen structure, fragment coverage, and local references are checked against the guide and existing mockup. The guide does not require a working backend or mandate Figma.
