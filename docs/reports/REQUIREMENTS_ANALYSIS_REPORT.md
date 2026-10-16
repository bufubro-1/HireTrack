# HireTrack — Requirement Analysis Report

**Date:** 16 October 2026

**Status:** Revised draft addressing professor feedback; UI mockups pending Barkın's contribution

**Course deliverable:** Requirements Analysis Artifacts, due 18 October 2026, 23:59

**Baseline:** [Requirements Definition Report](../REQUIREMENTS.md) v1.0.2 draft, [use-case definitions](../requirements/USE_CASES.md), [requirements specification](REQUIREMENTS_SPECIFICATION.md), and [week-two decisions](../WEEK_02_EFE.md)

## 1. Purpose and scope

This report gathers the requirements-analysis models for HireTrack's chartered MVP. It does not describe implemented behavior or certify acceptance. AI may extract qualifications and produce an uncertain, explainable assessment, but it never makes or initiates a hiring, rejection, or offer decision. Candidate information is minimized, protected by role and application scope, and audited without storing unnecessary raw content.

The report follows the [CMPE331 syllabus](../CMPE331/syllabus.md) requirement for a domain model, preliminary E-R diagram, and enough **data flow models** to cover meaningful execution flows. The [charter](../CMPE331/CHARTER.md) bounds product scope; the [personnel plan](../PERSONEL_PLAN.md) identifies current work owners. Editable PlantUML sources live in [dedicated analysis folders](../analysis/README.md); rendered SVGs appear in this report.

## 2. Modeling approach and artifacts

| Artifact | Purpose | Evidence |
|---|---|---|
| Domain model | Identify business concepts, responsibilities, and associations without committing to database layout | [Domain model](../analysis/data/DOMAIN_MODEL.md) |
| Draft E-R model | Make identifiers, logical relationships, cardinalities, and storage boundaries reviewable even with MongoDB | [E-R model](../analysis/data/ER_MODEL.md) |
| Data Flow Diagrams | Model external entities, numbered processes, stores, and labelled data flows—not control-flow branches | [Context](../analysis/behavior/CONTEXT.md), [Level 1](../analysis/behavior/LEVEL_1.md), [UC-01](../analysis/behavior/UC-01.md), [UC-02](../analysis/behavior/UC-02.md), [UC-03](../analysis/behavior/UC-03.md), [UC-04](../analysis/behavior/UC-04.md), [UC-05](../analysis/behavior/UC-05.md), [UC-06](../analysis/behavior/UC-06.md), [UC-07](../analysis/behavior/UC-07.md), [UC-08](../analysis/behavior/UC-08.md) |
| UI mockups | Show candidate, recruiter, and interviewer screen concepts distinct from implementation | **Pending Barkın's contribution to this PR**; [screen inventory](../FRONTEND_USER_FLOWS.md) is not a mockup |

The E-R diagram is a logical document-relationship design with **one box per planned MongoDB collection**, matching [Section 3.2](../ANALYSIS.md). Candidate contact, role names, and job qualifications are embedded; they are not independent collections. PDF bytes belong in GCS; MongoDB keeps secure metadata and an object reference. Application-scoped upload and own-read grants retain only hashes and expiry/use metadata, never raw secrets. AI processing and audit retain minimal structured outputs, versions, references, timestamps, and anomalies—not raw resumes, prompts, provider responses, tokens, or passwords.

The rendered domain and E-R diagrams are included in the [visual appendix](#appendix--rendered-analysis-diagrams), alongside every behavioral DFD. These are reviewable images rather than unrendered source blocks.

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

NFR-02 and NFR-04 appear in validation and scoped-access branches; NFR-03 informs internal authentication; NFR-05 and NFR-06 define storage and failure constraints; NFR-07 requires later automated journey tests. NFR-01, NFR-08, and NFR-09 concern implementation, measurement, or deployment rather than additional analysis entities. The existing [requirements test suite](../../backend/tests/requirements/) is planned acceptance evidence, not evidence that the features currently pass.

## 4. Consistency decisions and unresolved gaps

| Topic | Analysis treatment | Source and owner / next decision |
|---|---|---|
| Pipeline authority | Efe's W2-D01 decision limits transitions to a recruiter or a hiring manager relevant to the application, including `Offer` and `Rejected`. AI services and administrators cannot transition. | [W2-D01](../WEEK_02_EFE.md); Oğuzhan's workflow and scope review remains open. |
| Application and PDF flow | Application creation returns a one-time upload secret; a separate secret-protected request validates declared metadata before issuing a GCS target. Received bytes are verified before the file is linked or processed. Failed upload or extraction preserves the application. | [W2-D02](../WEEK_02_EFE.md), FR-04, UC-02, and OpenAPI now agree on two-stage validation. Efe and Kaan still need to define the post-upload verification interface; the current API ends at upload initiation. |
| Candidate access | Application ID alone grants neither upload nor own-read access. A later own-status read requires an emailed one-time code and short-lived application-scoped token; raw secrets and codes are not stored or logged. | [W2-D02](../WEEK_02_EFE.md); Emirhan must review expiry, retry, and abuse controls. Candidate AI assessment visibility is Kaan's decision. |
| Pipeline adjacency | The five named states are retained, but this analysis does not invent allowed state pairs or a notification trigger table. | Oğuzhan's week-two workflow rules remain required before implementation. |
| AI detail | Assessment stays advisory, linked to its application, with gaps, uncertainty, and anomalies. The exact structured profile schema, explanatory criterion breakdown, and retry/version rules are not asserted as approved. | Kaan/Efe: [AI/PDF boundaries](../ai/AI_PDF_BOUNDARIES.md), G-01–G-03, G-06, G-10, G-12. |
| Interview/notification contract | The diagrams model FR-12–FR-15 behavior but do not claim the missing scorecard/notification endpoints are implemented. | Efe/Oğuzhan to extend the OpenAPI contract. |
| Object-storage provider | Efe selected GCS under W2-D03; the charter, analysis, OpenAPI, and models now agree. | [W2-D03](../WEEK_02_EFE.md); Emirhan's region, access-policy, and signed-target review remains open. |
| PDF limits, retention, and delivery retry | No numeric limit, retention period, or retry count is promoted from a proposal to a requirement. | Efe/Kaan/Emirhan and Oğuzhan: open R-01, R-02, R-04 and AI/PDF draft proposals. |
| UI mockups | Screen inventory and demo UI are not analysis mockups. Barkın, the frontend owner, must contribute candidate, recruiter, and interviewer mockups to this PR; link and embed them here before re-review. | [Personnel plan](../PERSONEL_PLAN.md), [screen inventory](../FRONTEND_USER_FLOWS.md); **open PR blocker**. |

W2-D01–D03 are Efe's recorded design decisions, not evidence that Oğuzhan, Emirhan, or Kaan approved their separate work. Existing historical week reports are left unchanged.

The FR-04 two-stage validation wording is a 14 October analysis clarification for direct GCS upload, not a claim that Efe's previously approved v1.0 baseline or the new v1.0.2 draft has received a separate owner sign-off.

## 5. Review and delivery evidence

Review the models against all eight [use cases](../requirements/USE_CASES.md), the numbered [functional requirements](../REQUIREMENTS.md), the [OpenAPI draft](../../api/openapi.yaml), and the [AI/PDF boundaries](../ai/AI_PDF_BOUNDARIES.md). Planned failing acceptance tests must remain labeled as such.

| Professor feedback | Resolution in this revision |
|---|---|
| Behavioral models are flowcharts, not BPDs or DFDs | Replaced the eight decision-flow charts with data-flow diagrams, plus a context DFD and two-panel Level-1 DFD; arrows are labelled data exchanges and stores match the MongoDB design. |
| Diagrams should be added to the report | Rendered SVGs for the domain, E-R, context, Level-1, and all eight use-case DFDs are embedded below; editable PlantUML remains in dedicated folders. |
| No UI mockups | **Open:** Barkın must supply candidate, recruiter, and interviewer mockups to this same PR. A screen inventory or running demo is not treated as a mockup. |
| E-R diagram does not match MongoDB | Redrawn as the ten planned collections from Section 3.2, with candidate contact, roles, qualifications, and profile data embedded and GCS outside MongoDB. |

**Checks performed on 13 October 2026:** `git diff --check` passed. A local script checked all 12 new analysis/report Markdown files for balanced code fences, one Mermaid block per model, and valid relative links; it also parsed `api/openapi.yaml` with PyYAML—all passed. The 10 dedicated diagrams each passed `mermaid.parse` using Mermaid 11 with a temporary jsdom environment outside the repository; their report snapshots match the dedicated sources. The updated UC-02 acceptance test compiled, but `timeout 15s .venv/bin/python -m pytest tests/requirements/test_uc02_applications.py -vv -s` timed out while running the test. The backend currently exposes no application route, so no passing feature behavior is claimed. Parser success does not prove visual layout; a final rendered-diagram review remains for the human reviewer.

**Checks performed on 14 October 2026:** The current `origin/main` decisions were merged into the separate analysis branch without modifying frontend files. All 10 dedicated Mermaid diagrams passed `mermaid.parse` using a temporary Mermaid 11/jsdom 26 installation outside the repository. Their report snapshots, local Markdown links, code fences, and the merged OpenAPI YAML passed static checks; the updated UC-02 test compiled. `timeout 12s .venv/bin/python -m pytest tests/requirements/test_uc02_applications.py -q` timed out (`124`), so no passing application/upload behavior is claimed. The API still lacks post-upload verification and application routes; the diagrams describe requirements, not implemented endpoints. Visual layout and the human-owned PDF conversion remain to be reviewed.

**Checks performed on 16 October 2026:** A fresh `git fetch origin` succeeded and the worktree was clean before edits. PlantUML 1.2025.10 parsed and rendered all 13 revised diagrams using `PLANTUML_JAR=/tmp/hiretrack-plantuml.jar bash docs/analysis/render_diagrams.sh`; a contact sheet and the main data/DFD panels were visually inspected. A local static check confirmed all report links resolve, all 13 referenced SVGs exist, eight UC diagrams contain no `flowchart` source, and the E-R boxes exactly match the ten collection names in Section 3.2. `git diff --check` passed. These are **documentation/model checks**, not passing application acceptance tests. UI mockups, PDF conversion, and owner review remain open.

The branch and commit provide source-control evidence only. They do not prove GitHub Project linkage, all-owner review, model rendering, or passing feature tests. The current personnel plan assigns data/API decisions to Efe, workflow rules to Oğuzhan, AI/PDF decisions to Kaan, QA evidence to Umut, and GitHub Project management to Emirhan. Reviewers should link the acceptance evidence to the Project item when access is available; if access remains blocked, record that blocker and notify Emirhan. The human owner handles PDF conversion and external course submission.


## Appendix — Rendered Analysis Diagrams

The SVGs below are rendered from the editable PlantUML sources in the [data](../analysis/data/) and [behavior](../analysis/behavior/) folders. The DFD notation uses rectangles for external entities, ovals for numbered processes, cylinders for MongoDB data stores, and labelled arrows for data exchange. These are not temporal flowcharts. SVGs are scalable for the human-owned PDF conversion.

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

### UI mockups — pending frontend owner

Barkın will add the candidate, recruiter, and interviewer mockups to this same PR. The existing [screen inventory](../FRONTEND_USER_FLOWS.md) and demo implementation are input to those mockups, not substitutes for them. This report must embed the reviewed mockups before the PR is represented as fully addressing the professor's feedback.
