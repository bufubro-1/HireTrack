# HireTrack — Requirement Analysis Report

**Date:** 17 October 2026

**Status:** Integrated analysis draft with rendered DFD/data models and UI wireframes; human review and PDF submission pending

> **6 November 2026 — AWS-DOC-01 addendum:** This report and its rendered images
> preserve the October GCS analysis snapshot and historical checks. AWS is now
> the target cloud, with service selection open. Current editable model sources
> use a private-object-storage capability; their labels and the target diagram
> in the [AWS transition record](../architecture/AWS_TRANSITION.md) do not replace
> the retained GCS OpenAPI contract. The embedded SVGs/PDF exports have not been
> regenerated here. Review and regenerate current exports before a new course
> submission; no AWS deployment, new test pass or owner acceptance is implied.

**Course deliverable:** Requirements Analysis Artifacts, due 18 October 2026, 23:59

**Baseline:** [Requirements Definition Report](../REQUIREMENTS.md) v1.0.3 analysis draft, [use-case definitions](../requirements/USE_CASES.md), [requirements specification](../planning/REQUIREMENTS_SPECIFICATION.md), [Efe decisions](../reports/efe/WEEK_02_EFE.md), [Kaan decisions](../reports/kaan/WEEK_02_DECISIONS.md), and [Oğuzhan workflow review](../reports/oguzhan/WEEK_02_WORKFLOW.md)

## 1. Purpose and scope

This report gathers the requirements-analysis models for HireTrack's chartered MVP. It does not describe implemented behavior or certify acceptance. AI may extract qualifications and produce an uncertain, explainable assessment, but it never makes or initiates a hiring, rejection, or offer decision. Candidate information is minimized, protected by role and application scope, and audited without storing unnecessary raw content.

The report follows the [CMPE331 syllabus](syllabus.md) requirement for a domain model, preliminary E-R diagram, and enough **data flow models** to cover meaningful execution flows. The [charter](CHARTER.md) bounds product scope; the [personnel plan](../PERSONEL_PLAN.md) identifies current work owners. Editable PlantUML sources live in [dedicated analysis folders](../analysis/README.md); rendered SVGs appear in this report.

## 2. Modeling approach and artifacts

| Artifact | Purpose | Evidence |
|---|---|---|
| Domain model | Identify business concepts, responsibilities, and associations without committing to database layout | [Domain model](../analysis/data/DOMAIN_MODEL.md) |
| Draft E-R model | Make identifiers, logical relationships, cardinalities, and storage boundaries reviewable even with MongoDB | [E-R model](../analysis/data/ER_MODEL.md) |
| Data Flow Diagrams | Model external entities, numbered processes, stores, and labelled data flows—not control-flow branches | [Context](../analysis/behavior/CONTEXT.md), [Level 1](../analysis/behavior/LEVEL_1.md), [UC-01](../analysis/behavior/UC-01.md), [UC-02](../analysis/behavior/UC-02.md), [UC-03](../analysis/behavior/UC-03.md), [UC-04](../analysis/behavior/UC-04.md), [UC-05](../analysis/behavior/UC-05.md), [UC-06](../analysis/behavior/UC-06.md), [UC-07](../analysis/behavior/UC-07.md), [UC-08](../analysis/behavior/UC-08.md) |
| UI mockups | Show candidate, recruiter, and interviewer screen concepts distinct from implementation | The 18 rendered views in the UI Mockups appendix below, based on Barkın's [15-screen prototype](../../frontend/public/mockups/index.html) and [UI Spec Lite](../frontend/UI_SPEC_LITE.md) |

The E-R diagram is a logical document-relationship design with **one box per planned MongoDB collection**, matching [Section 3.2](../ANALYSIS.md). Candidate contact, role names, and job qualifications are embedded; they are not independent collections. PDF bytes belong in GCS; MongoDB keeps secure metadata and an object reference. Application-scoped upload and own-read grants retain only hashes and expiry/use metadata, never raw secrets. AI processing and audit retain minimal structured outputs, versions, references, timestamps, and anomalies—not raw resumes, prompts, provider responses, tokens, or passwords.

The rendered domain, E-R, and behavioral DFDs appear in the [visual appendix](#appendix--rendered-analysis-diagrams); all UI wireframes appear in the [UI appendix](#appendix--ui-mockups). The images are reviewable without running the prototype or compiling PlantUML.

## 3. Functional traceability

| Requirement | Behavioral model | Data concept or control |
|---|---|---|
| FR-01–FR-02 | UC-01 | Requisition, qualifications, publication state, audit |
| FR-03–FR-04 | UC-02 | Candidate contact, application-scoped access, two-stage PDF validation, resume metadata |
| FR-05 | UC-02, UC-03 | Processing result and recoverable extraction anomaly |
| FR-06–FR-08 | UC-03 | Structured profile/assessment, uncertainty, advisory-only control |
| FR-09–FR-10 | UC-04 | Human transition actor, relevant-application scope, state, time |
| FR-11 | UC-06 | Authorized application scope and job/state filtering |
| FR-12–FR-14 | UC-05 | Interview assignment and submitted scorecard |
| FR-15 | UC-04, UC-08 | Candidate-safe notification event and delivery state |
| FR-16 | UC-01, UC-03–UC-07 | Authentication, RBAC, and application-level scope |
| FR-17 | UC-07 | Internal user, role assignment, administrative audit |
| FR-18 | UC-01–UC-05, UC-07–UC-08 | Human/service audit references and anomalies |

NFR-02 and NFR-04 appear in validation and scoped-access branches; NFR-03 informs internal authentication; NFR-05 and NFR-06 define storage and failure constraints; NFR-07 requires later automated journey tests. NFR-01, NFR-08, and NFR-09 concern implementation, measurement, or deployment rather than additional analysis entities. The existing [requirements test suite](../../backend/tests/requirements) is planned acceptance evidence, not evidence that the features currently pass.

## 4. Consistency decisions and unresolved gaps

| Topic | Analysis treatment | Source and owner / next decision |
|---|---|---|
| Pipeline authority | Efe's W2-D01 decision limits transitions to a recruiter or a hiring manager relevant to the application, including `Offer` and `Rejected`. AI services and administrators cannot transition. | [W2-D01](../reports/efe/WEEK_02_EFE.md); Oğuzhan's workflow and scope review remains open. |
| Application and PDF flow | Application creation returns a one-time upload secret; a separate secret-protected request validates declared metadata before issuing a GCS target. Received bytes are verified before the file is linked or processed. Failed upload or extraction preserves the application. | [W2-D02](../reports/efe/WEEK_02_EFE.md), FR-04, UC-02, and OpenAPI now agree on two-stage validation. Efe and Kaan still need to define the post-upload verification interface; the current API ends at upload initiation. |
| Candidate access | Application ID alone grants neither upload nor own-read access. A later own-status read requires an emailed one-time code and short-lived application-scoped token; raw secrets and codes are not stored or logged. Candidate own-view excludes assessment, gaps, rating, and anomaly data under W2-D04a. | [W2-D02](../reports/efe/WEEK_02_EFE.md), [Kaan W2-D04a](../reports/kaan/WEEK_02_DECISIONS.md); Emirhan still reviews expiry, retry, and abuse controls. |
| Pipeline adjacency | The five named states remain. Oğuzhan accepted a forward-only six-edge proposal for his workflow scope on 16 October; Efe/QA shared acceptance, scope proof, and API integration remain open. | [Workflow §3 and §11](../reports/oguzhan/WEEK_02_WORKFLOW.md). Do not present the matrix as implemented or jointly approved. |
| AI detail | Kaan selected a minimal profile/criterion schema, stage-attempt records, safe anomaly codes, result-only audit events, code-calculated rating, and profile-derived embeddings. The MVP uses Gemini with synthetic data only and masks selected identifiers before provider transfer. | [Kaan decision record](../reports/kaan/WEEK_02_DECISIONS.md), [schema](../ai/PROFILE_ASSESSMENT_SCHEMA.md). Exact Gemini model, vector index placement, Efe API integration, and Emirhan security review remain open. |
| Interview/notification contract | The diagrams model FR-12–FR-15 behavior but do not claim the missing scorecard/notification endpoints are implemented. | Efe/Oğuzhan to extend the OpenAPI contract. |
| Object-storage provider | Efe selected GCS under W2-D03; the charter, analysis, OpenAPI, and models now agree. | [W2-D03](../reports/efe/WEEK_02_EFE.md); Emirhan's region, access-policy, and signed-target review remains open. |
| PDF limits, retention, and delivery retry | Kaan selected 5 MB, 10 pages, and approximately 30,000 LLM-input characters; only the exact MB-to-byte interpretation and post-upload API shape await review. Kaan's AI retry rules are recorded; resume/audit retention and notification provider/retry remain open. | [Kaan W2-D04b and W2-D06](../reports/kaan/WEEK_02_DECISIONS.md); Efe/Emirhan R-02 and Oğuzhan/Emirhan R-04 still need decisions. |
| UI mockups | Barkın's 15-screen prototype is in current main. The 18 static PlantUML Salt views below cover those screens plus recovery/uncertainty/denial states; they do not imply implemented features or final team acceptance. | [Barkın delivery](../reports/barkin/WEEK_02_BARKIN.md), [UI specification](../frontend/UI_SPEC_LITE.md), and the UI Mockups appendix in this report. |

W2-D01–D03 are Efe's recorded decisions; Kaan's W2-D04–D09 and Oğuzhan's limited transition preference have their own dated owner records. None is evidence of every owner's API/security/QA approval. Historical week reports remain unchanged apart from a dated source-alignment addendum.

The FR-04 two-stage validation wording is a 14 October analysis clarification for direct GCS upload, not a claim that Efe's previously approved v1.0 baseline or the new v1.0.2 draft has received a separate owner sign-off.

## 5. Review and delivery evidence

Review the models against all eight [use cases](../requirements/USE_CASES.md), the numbered [functional requirements](../REQUIREMENTS.md), the [OpenAPI draft](../../api/openapi.yaml), and the [AI/PDF boundaries](../ai/AI_PDF_BOUNDARIES.md). Planned failing acceptance tests must remain labeled as such.

| Professor feedback | Resolution in this revision |
|---|---|
| Behavioral models are flowcharts, not BPDs or DFDs | Replaced the eight decision-flow charts with data-flow diagrams, plus a context DFD and two-panel Level-1 DFD; arrows are labelled data exchanges and stores match the MongoDB design. |
| Diagrams should be added to the report | Rendered SVGs for the domain, E-R, context, Level-1, and all eight use-case DFDs are embedded below; editable PlantUML remains in dedicated folders. |
| No UI mockups | Addressed with Barkın's prototype and 18 rendered, English PlantUML Salt wireframes covering all 15 views plus three error/uncertainty states; formal team review remains open. |
| E-R diagram does not match MongoDB | Redrawn as the ten planned collections from Section 3.2, with candidate contact, roles, qualifications, and profile data embedded and GCS outside MongoDB. |

**Checks performed on 13 October 2026:** `git diff --check` passed. A local script checked all 12 new analysis/report Markdown files for balanced code fences, one Mermaid block per model, and valid relative links; it also parsed `api/openapi.yaml` with PyYAML—all passed. The 10 dedicated diagrams each passed `mermaid.parse` using Mermaid 11 with a temporary jsdom environment outside the repository; their report snapshots match the dedicated sources. The updated UC-02 acceptance test compiled, but `timeout 15s .venv/bin/python -m pytest tests/requirements/test_uc02_applications.py -vv -s` timed out while running the test. The backend currently exposes no application route, so no passing feature behavior is claimed. Parser success does not prove visual layout; a final rendered-diagram review remains for the human reviewer.

**Checks performed on 14 October 2026:** The current `origin/main` decisions were merged into the separate analysis branch without modifying frontend files. All 10 dedicated Mermaid diagrams passed `mermaid.parse` using a temporary Mermaid 11/jsdom 26 installation outside the repository. Their report snapshots, local Markdown links, code fences, and the merged OpenAPI YAML passed static checks; the updated UC-02 test compiled. `timeout 12s .venv/bin/python -m pytest tests/requirements/test_uc02_applications.py -q` timed out (`124`), so no passing application/upload behavior is claimed. The API still lacks post-upload verification and application routes; the diagrams describe requirements, not implemented endpoints. Visual layout and the human-owned PDF conversion remain to be reviewed.

**Checks performed on 16 October 2026:** A fresh `git fetch origin` succeeded and the worktree was clean before edits. PlantUML 1.2025.10 parsed and rendered all 13 revised diagrams using `PLANTUML_JAR=/tmp/hiretrack-plantuml.jar bash docs/analysis/render_diagrams.sh`; a contact sheet and the main data/DFD panels were visually inspected. A local static check confirmed all report links resolve, all 13 referenced SVGs exist, eight UC diagrams contain no `flowchart` source, and the E-R boxes exactly match the ten collection names in Section 3.2. `git diff --check` passed. These are **documentation/model checks**, not passing application acceptance tests. UI mockups, PDF conversion, and owner review remain open.

**Checks performed on 17 October 2026:** The branch was updated from `origin/main`, including Barkın's current prototype and UI Spec Lite. The instructor-provided [UI Spec Lite guide](<../frontend/UI_Spec_Lite_Guide(2).md>) was checked against the screen specification; its Application metadata and per-screen Purpose, Layout, Components, Actions, Navigation, User Flow, and Notes sections are present. PlantUML 1.2025.10 rendered all 31 diagrams, including 18 Salt UI wireframes. Static checks confirmed that all 31 report images resolve, all rendered SVGs parse as XML, the OpenAPI YAML parses, and its anomaly-code enumeration has 12 values. `git diff --check` passed. The first focused schema test attempt could not collect because `jsonschema` was missing from the backend virtual environment. After installing the dependency already declared in `backend/requirements.txt`, `cd backend && .venv/bin/python -m pytest tests/test_schema_validation.py -q` passed: **8 passed, 1 deprecation warning**. These are schema/model/document checks, not evidence that application routes or acceptance tests pass. Human PDF conversion, visual PDF review, and formal owner review remain open.

The branch and commit provide source-control evidence only. They do not prove GitHub Project linkage, all-owner review, model rendering, or passing feature tests. The current personnel plan assigns data/API decisions to Efe, workflow rules to Oğuzhan, AI/PDF decisions to Kaan, QA evidence to Umut, and GitHub Project management to Emirhan. Reviewers should link the acceptance evidence to the Project item when access is available; if access remains blocked, record that blocker and notify Emirhan. The human owner handles PDF conversion and external course submission.


## Appendix — Rendered Analysis Diagrams

The SVGs below are rendered from the editable PlantUML sources in the [data](../analysis/data) and [behavior](../analysis/behavior) folders. The DFD notation uses rectangles for external entities, ovals for numbered processes, cylinders for MongoDB data stores, and labelled arrows for data exchange. These are not temporal flowcharts. SVGs are scalable for the human-owned PDF conversion.

### Domain model

![Conceptual HireTrack domain model](../analysis/rendered/DOMAIN_MODEL.svg)

The conceptual candidate and assignment classes are **not** separate MongoDB collections. See the [domain interpretation](../analysis/data/DOMAIN_MODEL.md).

### Preliminary E-R model

![MongoDB-aligned preliminary E-R diagram](../analysis/rendered/ER_MODEL.svg)

The ten boxes are the ten planned MongoDB collections; embedded candidate, role, qualification, and profile data are attributes. GCS stores PDF bytes outside MongoDB. See the [storage mapping](../analysis/data/ER_MODEL.md).

### Context DFD

![HireTrack context data flow diagram](../analysis/rendered/CONTEXT.svg)

### Level-1 DFD — two readable panels

![Level-1 DFD panel A: jobs, applications, AI assessment, and human transitions](../analysis/rendered/LEVEL_1_A.svg)

![Level-1 DFD panel B: interviews, scoped search, administration, and notifications](../analysis/rendered/LEVEL_1_B.svg)

Both panels together decompose process 0; the [Level-1 source](../analysis/behavior/LEVEL_1.md) explains the store numbering and context balance.

### Use-case DFDs

**UC-01 — Requisition management**

![UC-01 requisition management data flow diagram](../analysis/rendered/UC-01.svg)

**UC-02 — Application, resume, and own-status access**

![UC-02 application and resume data flow diagram](../analysis/rendered/UC-02.svg)

**UC-03 — Advisory AI assessment**

![UC-03 advisory assessment data flow diagram](../analysis/rendered/UC-03.svg)

**UC-04 — Human-controlled pipeline transition**

![UC-04 human pipeline transition data flow diagram](../analysis/rendered/UC-04.svg)

**UC-05 — Interview assignment and scorecard**

![UC-05 interview and scorecard data flow diagram](../analysis/rendered/UC-05.svg)

**UC-06 — Scoped application search**

![UC-06 scoped search data flow diagram](../analysis/rendered/UC-06.svg)

**UC-07 — Internal user and role administration**

![UC-07 administration data flow diagram](../analysis/rendered/UC-07.svg)

**UC-08 — Candidate-safe status notification**

![UC-08 notification data flow diagram](../analysis/rendered/UC-08.svg)

## Appendix — UI Mockups

These rendered PlantUML Salt wireframes are documentation views of Barkın's
[interactive HTML prototype](../../frontend/public/mockups/index.html) and
[English UI specification](../frontend/UI_SPEC_LITE.md), not browser
screenshots or working product screens. The editable source is
[UI_WIREFRAMES.puml](../analysis/frontend/UI_WIREFRAMES.puml). All 15 navigation
views and three important alternate states are included in this single report.
All displayed identities, ratings, dates, and records are fictional.

| Persona | Views | Requirement/use case |
|---|---|---|
| Candidate | Open roles, role detail, application, review, confirmation, recovery | FR-02–FR-05 / UC-02 |
| Internal sign-in | Staff sign-in | FR-16 |
| Recruiter / relevant manager | Overview, requisition, applications, advisory assessment, pipeline, scorecard review | FR-01–FR-02, FR-06–FR-11, FR-14 / UC-01, UC-03, UC-04, UC-06 |
| Assigned interviewer | Assignments, scorecard, result, access-denied state | FR-12–FR-14 / UC-05 |

### Candidate

![Open roles UI mockup](../analysis/rendered/UI_CAREERS.svg)

Published openings only; search, location filtering, and loading/empty/error states are part of the source specification.

![Role detail UI mockup](../analysis/rendered/UI_ROLE.svg)

Required and preferred qualifications remain distinct. Candidate membership is not required.

![Application form UI mockup](../analysis/rendered/UI_APPLICATION.svg)

The form requests only minimum contact and a PDF. It does not expose an AI assessment.

![Application review UI mockup](../analysis/rendered/UI_APPLICATION_REVIEW.svg)

Review and explicit submission are separate from data entry.

![Application confirmation UI mockup](../analysis/rendered/UI_CONFIRMATION.svg)

The application begins in `Applied`; no real application is created by the prototype.

![Application failure and recovery UI mockup](../analysis/rendered/UI_APPLICATION_ERROR.svg)

A failed upload does not erase a previously created application. Retry must avoid a duplicate submission.

### Internal Sign-In and Recruitment

![Staff sign-in UI mockup](../analysis/rendered/UI_LOGIN.svg)

There is no public internal-user registration.

![Recruitment overview UI mockup](../analysis/rendered/UI_OVERVIEW.svg)

Counts and records are synthetic and scoped to the authorized user.

![Job requisition UI mockup](../analysis/rendered/UI_REQUISITION.svg)

The example shows a recruiter-owned draft/publication layout; a hiring manager does not gain editing permission from this illustration.

![Applications list UI mockup](../analysis/rendered/UI_APPLICATIONS.svg)

Job/stage filters apply only to authorized applications. Processing status is not a candidate ranking.

![Advisory assessment UI mockup](../analysis/rendered/UI_ASSESSMENT.svg)

The example rating is fictional; criterion evidence and uncertainty must be visible. AI never makes a hiring decision.

![Uncertain assessment UI mockup](../analysis/rendered/UI_ASSESSMENT_UNCERTAIN.svg)

No numeric rating appears when all criteria are unknown. Human review remains possible after AI failure.

![Human pipeline review UI mockup](../analysis/rendered/UI_PIPELINE.svg)

Only a recruiter or relevant hiring manager can request an allowed transition. The wireframe does not implement one.

### Interviewer and Scorecard Review

![Assigned interviews UI mockup](../analysis/rendered/UI_INTERVIEWS.svg)

Interviewers only see assigned work. Empty and denied states are explicit.

![Interviewer scorecard UI mockup](../analysis/rendered/UI_SCORECARD.svg)

Criterion names and rating scale are placeholders until the shared scorecard contract is approved.

![Scorecard submission result UI mockup](../analysis/rendered/UI_SCORECARD_RESULT.svg)

Submitting feedback leaves the application in `Technical Interview`; it does not create an offer or rejection.

![Recruiter scorecard review UI mockup](../analysis/rendered/UI_SCORECARD_REVIEW.svg)

The reviewer sees interviewer identity, time, ratings, and written evidence within scope.

![Interviewer access denial UI mockup](../analysis/rendered/UI_SCORECARD_DENIED.svg)

An unassigned interviewer or one facing a changed stage cannot submit or inspect protected candidate details.

Candidate AI results remain hidden. A scorecard or AI result never initiates
an offer, rejection, or any other pipeline transition. The mockups do not
settle the unapproved scorecard rubric or backend API details.
