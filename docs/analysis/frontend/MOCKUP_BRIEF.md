# HireTrack — Frontend Mockup and Design Reference

**Owner:** Barkın Yılmaz, Frontend Engineer  
**Date:** 13 October 2026  
**Week:** 2, 12–18 October 2026  
**Status:** Design proposal; human/team review pending

## Scope



This deliverable covers Barkın's frontend work and the carried-over screen inventory. It does not claim completion of other owners' domain/E-R models or the complete team analysis report. Sources: [course syllabus](../../CMPE331/syllabus.md), [Charter](../../CMPE331/CHARTER.md), [personnel plan](../../PERSONEL_PLAN.md), [requirements](../../REQUIREMENTS.md), [use cases](../../requirements/USE_CASES.md), [analysis](../../ANALYSIS.md), and [OpenAPI](../../../api/openapi.yaml).

## Open the artifact

The instructor-format English screen specification is [UI_SPEC_LITE.md](UI_SPEC_LITE.md). It defines ApplicationName, Description, Actors, Style, and all 15 screens using Purpose, Layout, Components, Actions, Navigation, User Flow, and Notes. Use that file as portable input for an AI-assisted mockup tool; this brief remains the evidence and decision reference. The instructor's Pivot Table Builder example is a format example, not HireTrack scope.

Run the existing frontend with `pnpm dev`, then open **http://127.0.0.1:5173/mockups/index.html**. The mockup can also be opened as a local [HTML file](../../../frontend/public/mockups/index.html); CSS and JavaScript are bundled alongside it. It loads no remote fonts, images, libraries, or services. Use the left navigation to inspect all screens, and state selectors to inspect success/error/uncertainty layouts. Browser printing exports the currently selected screen, not the entire screen collection.

This is a separate HTML/CSS/JavaScript design prototype. It does not change production routes or implement authentication, uploads, assessments, scorecard submission, or transitions. All identities, dates, scores, and records are synthetic. Inputs are not saved, transmitted, or shared between screens. Screen navigation represents possible journeys; it does not grant permissions or authenticate users. English is used throughout this review artifact; the product's English/Turkish support remains intact.

## Content reference for design

| Experience | Required content and actions | Boundaries |
|---|---|---|
| Candidate | Published role title, description, location, employment, required/preferred qualifications; name, email, optional phone, PDF selection; review and confirmation | No speculative profile fields or mandatory candidate membership. PDF size limit/ownership/upload completion remain open backend decisions. |
| Recruiter | Openings and applications; requisition fields; role/stage filtering; candidate profile; AI fit explanation/gaps/uncertainty; pipeline and scorecard evidence | No automatic offer/rejection, no automatic ranking assumption. Hiring manager sees relevant applications and cannot mutate openings. |
| Interviewer | Only assigned candidates; role criteria; structured-rating placeholders, evidence-based written feedback; review result | Assignment enforced by backend. Criterion names, numerical scale, required ratings, and Not assessed policy await the shared scorecard contract. No arbitrary numerical rubric is enforced by the mockup. |
| Shared | Loading, empty, validation, permission denial, service failure/retry, processing failure, uncertainty | Errors retain user context. Parsing/AI failures preserve applications. Sensitive raw prompts, tokens, and provider errors are never displayed. |

## Screen coverage and traceability

| Mockup screen | Fragment | FR / use case | Interaction or state coverage |
|---|---|---|---|
| Open roles | `#careers` | FR-03 / UC-02 | Role search; results, loading, empty, service failure |
| Role detail | `#job` | FR-02–FR-03 / UC-02 | Required/preferred qualifications, application entry |
| Application | `#application` | FR-03–FR-05 / UC-02 | Contact/PDF layout; field validation examples |
| Application review | `#application-review` | FR-03–FR-05 / UC-02 | Separate review/edit step; submitting, submission error, and upload-only recovery |
| Confirmation | `#submitted` | FR-03–FR-05 / UC-02 | Illustrative Applied success state after explicit submission |
| Staff sign in | `#login` | FR-16 / NFR-03 | Internal account entry, no public registration |
| Recruiter overview | `#overview` | FR-11 / UC-06 | Role and application/stage counts; synthetic recent records |
| Job management | `#requisitions` | FR-01–FR-02 / UC-01 | Requisition draft and publication form |
| Applications | `#candidates` | FR-11 / UC-06 | Role and stage filters; visible AI processing states |
| Candidate and AI review | `#assessment` | FR-06–FR-08, FR-18 / UC-03 | Completed/pending/processing/failed/uncertain layouts; profile, gaps, explanation, audit metadata |
| Pipeline | `#pipeline` | FR-09–FR-11, FR-15 / UC-04 | Five stages; human transition-review layout; no live state changes |
| Assigned interviews | `#interviews` | FR-12 / UC-05 | Assigned, no assignments, access denied |
| Interview scorecard | `#scorecard` | FR-13 / UC-05 | Proposed rubric/feedback; validation, submitted, submission error |
| Scorecard result | `#scorecard-result` | FR-13, FR-18 / UC-05 | Separate illustrative result with application/interviewer/time, no pipeline change |
| Recruiter scorecard review | `#review` | FR-14 / UC-05 | Interviewer identity/time, ratings, feedback, unassessed criteria |

Application entry, review, and confirmation are separate screens. Sample contact/PDF values on the review screen are fixed design content; values typed into the entry screen are not transferred or saved. The submission button opens only an illustrated result. Candidate-row links now select the corresponding fixed synthetic identity, role, application stage, and AI processing state. This does not retrieve real records. The illustrative 82/100 AI rating demonstrates hierarchy and explanation, not model output. Failed/uncertain results have no numeric fit rating. Candidate ranking and scorecard aggregation require explicit team agreement before implementation.

## Frontend navigation model

The diagram maps visible screens and human interactions; it supplements rather than replaces the team's backend behavior models.

```mermaid
flowchart TD
  C[Candidate: published roles] --> D[Role detail]
  D --> A[Contact and PDF form]
  A --> V{Valid input and upload?}
  V -->|No| E[Show field or upload error; retain context]
  E --> A
  V -->|Yes| R[Review details]
  R -->|Edit| A
  R -->|Explicit submission| S[Applied confirmation]
  L[Internal sign in] --> P{Role and assignment scope}
  P -->|Recruiter / authorized manager| O[Recruitment overview]
  O --> F[Filtered applications]
  F --> AI[Candidate and advisory AI review]
  AI --> H[Human-controlled transition review]
  O --> J[Recruiter/admin: opening management]
  P -->|Assigned interviewer| I[Assigned interviews]
  I --> SC[Scorecard and written evidence]
  SC -->|Explicit submission| SR[Authorized recruiter/manager review]
  P -->|No permission| X[Access denied]
```

## Carried-over work and next decisions

- The historical [Week 1 closure](../../reports/WEEK_01_CLOSURE_REPORT.md) predates the new [flow inventory](../../FRONTEND_USER_FLOWS.md). Preserve that historical assessment. The inventory now exists in main (`41feb16`); this Week 2 artifact adds the previously missing interviewer screen designs. Team approval and Project acceptance evidence are still pending.
- Efe/Oğuzhan: agree interviewer assignments, scorecard fields/rating scale, and transition authorization/allowed edges. Do not implement them from visual examples alone.
- Efe/Kaan/Emirhan: settle candidate ownership, PDF limit, signed-upload completion/recovery, and assessment response availability.
- Barkın: refine these layouts after human review; retain English-first copy, Turkish product support, responsive behavior, and uncertainty visibility.
- Emirhan owns GitHub Project access and the carried-over BLK-01. Project updates and reviewer assignment are not claimed without successful access.
- This artifact is prepared for review, not accepted or final. No email is sent and no external course submission is performed.

## Validation

Prototype tests live in [mockup.test.ts](../../../frontend/src/mockup.test.ts). They verify all screen fragments, processing-state visibility, interviewer failure states, filters, and the absence of transmission/storage side effects. Product regression checks remain `pnpm test`, `pnpm lint`, and `pnpm build` in `frontend`. Visual browser inspection covers the sample review layouts. Record actual command results in the PR handoff; unrendered diagrams or unavailable review access must not be described as verified.

**Validation evidence — 13 October 2026:** `pnpm test`: 29 passed (including 5 prototype tests); `pnpm lint`: passed; `pnpm build`: passed. Candidate/AI review and interviewer scorecard layouts were visually inspected in the in-app browser. Relative links in this brief were checked. The Mermaid navigation model is provided as source and has not been independently rendered. GitHub Project/reviewer acceptance is not verified.

## Owner design review — 16 October 2026

Barkın accepted the existing simple layout and information density of Open roles and Role detail, and requested continuing with the application flow. This is a scoped owner preference, not acceptance of the full mockup or the team's API/workflow contracts.

The application mockup now separates contact/resume, review, and confirmation (14 navigation views in total). It includes field errors, disabled submitting state, uncertain submission recovery, and upload-only retry after application creation. The public application/upload-secret contract in current `origin/main` provides the ownership baseline; no secret is displayed or implemented in this mockup. Kaan's W2-D04b records proposed PDF limits, while the API still references R-01 as pending, so this review does not silently finalize numerical limits. Candidate AI output remains hidden; candidates see submission/status information only.

Next: Barkın reviews this three-step application layout, then recruiter and interviewer layouts. Efe/Kaan/Emirhan still need to align upload limits and retry/security details; Efe/Oğuzhan must settle the scorecard schema. Production integrations and historical reports are unchanged.

**Validation — 16 October 2026:** `pnpm test`: 31 passed (7 prototype tests); `pnpm lint` and `pnpm build`: passed. The separate application-review screen was visually checked in the browser. This records technical checks, not owner acceptance of the application design.

### Recruiter design review iteration

Barkın accepted the three-step application mockup and requested continuing to recruiter screens. Application design acceptance is scoped to the prototype; live upload/ownership/retry integration remains pending.

The recruiter iteration connects each synthetic candidate to its corresponding detail screen, adds filter counts/empty-state clearing, retains failed/uncertain records for manual review, and separates AI findings from human pipeline actions. Detail shows minimal contact/application information, job context, uncertainty/gaps, and metadata references. No raw prompts or credentials are displayed.

The transition-review layout follows `origin/main:docs/workflow/WEEK_02_WORKFLOW.md` §3–4: Applied → Screened/Rejected; Screened → Technical Interview/Rejected; Technical Interview → Offer/Rejected; Offer and Rejected terminal. The displayed actor is a recruiter; relevant hiring-manager scope requires server enforcement. Administrator/interviewer/service identities cannot initiate transitions. This illustrates the current proposal, not final team approval or a working authorization implementation. Review buttons never move cards, save decisions, create audit records, or send notifications. Candidate AI-based ranking remains outside this iteration.

Next owner review: Applications → Candidate & AI review → Pipeline. Interviewer scorecard criteria and unresolved team decisions remain separate review items. Historical reports and production frontend routes are preserved.

**Recruiter iteration validation — 16 October 2026:** 33 tests passed (9 prototype tests); lint and build passed. Candidate B's Uncertain detail and the application list were inspected in the browser. Filter count/reset, candidate identity/state selection, allowed target previews, and absence of card mutation have automated coverage. Owner acceptance of this recruiter iteration is pending.

### Interviewer design review iteration — 16 October 2026

Barkın accepted the recruiter Applications → Candidate & AI review → Pipeline layout and requested continuing with interviewer screens. This records prototype design preference, not authorization to make hiring decisions or acceptance of backend contracts.

The prototype now has 15 navigation views. Assigned interviews shows Sample Candidate C, DEMO-03, active assignment, and Technical Interview context; empty/denied states reveal no other candidates. Scorecard records fictional written evidence and limitations, with criterion/rating placeholders instead of an invented 1–5 scale. This follows the unresolved rubric boundary in `origin/main:docs/workflow/WEEK_02_WORKFLOW.md` §5. Neither criterion names nor numeric scale are finalized here.

Submission-state previews cover validation, submitting, error/retry, submitted, removed assignment, and changed application stage. Locked states disable form controls and remove the result link; switching to the error/retry preview retains any text still in the page. These are illustrative UI states, not authorization checks. Navigation/reload discards entered text; feedback is never persisted or sent. The result uses fixed synthetic content, interviewer identity/time, and explicitly retains Technical Interview. The recruiter review uses the same candidate/application context, shows Not assessed separately, and computes no aggregate or hiring threshold.

The former numerical rubric illustration is superseded by placeholders; historical validation results above remain unchanged. Efe/Oğuzhan still own scorecard criteria, scale, assignment scope, and revision/retry policy. Interviewer layout acceptance is pending Barkın's next review; Project and final team acceptance remain unverified.

**Interviewer iteration validation — 16 October 2026:** 36 tests passed (12 prototype tests); lint and build passed. The scorecard layout was visually inspected in the browser. Automated checks cover assignment/stage locking, feedback retention while inspecting error states, no invented numerical scale, matching candidate review context, and no pipeline change from a scorecard result.

### Owner walkthrough completed — 16 October 2026

Barkın accepted the interviewer Assigned interviews → Scorecard → Scorecard result and recruiter scorecard-review layout, then requested the weekly delivery summary. Together with the candidate and recruiter feedback above, this completes the frontend owner's prototype-layout walkthrough. It does not close unresolved API/schema decisions or establish team/course approval. The consolidated output, evidence, and remaining review/Project work are recorded in [WEEK_02_BARKIN.md](../../WEEK_02_BARKIN.md).

### UI Spec Lite guide alignment — 16 October 2026

After the owner supplied UI Spec Lite (Educational Standard), a format review found that the visual mockup and evidence brief did not replace its per-screen Markdown specification. [UI_SPEC_LITE.md](UI_SPEC_LITE.md) now provides that missing artifact with the guide's seven sections in order for each screen. Recommended layout/component vocabulary is used, with prototype behavior explicitly separated from intended product actions. Existing visuals and live routes are unchanged. Figma is an example tool in the guide, not a mandatory export format; no Figma import or approval is claimed.
