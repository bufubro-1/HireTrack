# HireTrack — Requirement Analysis Report

**Date:** 14 October 2026

**Status:** Updated draft for owner and human review

**Course deliverable:** Requirements Analysis Artifacts, due 18 October 2026, 23:59

**Baseline:** [Requirements Definition Report](../REQUIREMENTS.md) v1.0.2 draft, [use-case definitions](../requirements/USE_CASES.md), [requirements specification](REQUIREMENTS_SPECIFICATION.md), and [week-two decisions](../WEEK_02_EFE.md)

## 1. Purpose and scope

This report gathers the requirements-analysis models for HireTrack's chartered MVP. It does not describe implemented behavior or certify acceptance. AI may extract qualifications and produce an uncertain, explainable assessment, but it never makes or initiates a hiring, rejection, or offer decision. Candidate information is minimized, protected by role and application scope, and audited without storing unnecessary raw content.

The report follows the [CMPE331 syllabus](../CMPE331/syllabus.md) requirement for a domain model, preliminary E-R diagram, and enough business-process diagrams to cover meaningful execution flows. The [charter](../CMPE331/CHARTER.md) bounds product scope; the [personnel plan](../PERSONEL_PLAN.md) identifies current work owners. Mermaid source diagrams live in [dedicated analysis folders](../analysis/README.md), where GitHub can render each one.

## 2. Modeling approach and artifacts

| Artifact | Purpose | Evidence |
|---|---|---|
| Domain model | Identify business concepts, responsibilities, and associations without committing to database layout | [Domain model](../analysis/data/DOMAIN_MODEL.md) |
| Draft E-R model | Make identifiers, logical relationships, cardinalities, and storage boundaries reviewable even with MongoDB | [E-R model](../analysis/data/ER_MODEL.md) |
| Business-process models | Trace actor actions, system checks, alternatives, and observable results for every defined use case | [UC-01](../analysis/behavior/UC-01.md), [UC-02](../analysis/behavior/UC-02.md), [UC-03](../analysis/behavior/UC-03.md), [UC-04](../analysis/behavior/UC-04.md), [UC-05](../analysis/behavior/UC-05.md), [UC-06](../analysis/behavior/UC-06.md), [UC-07](../analysis/behavior/UC-07.md), [UC-08](../analysis/behavior/UC-08.md) |

The E-R diagram is a logical design exercise, not an assertion that every box becomes a MongoDB collection. Candidate contact and qualifications are embedded in the current OpenAPI shapes. PDF bytes belong in GCS; MongoDB keeps secure metadata and an object reference. Application-scoped upload and own-read grants retain only hashes and expiry/use metadata, never raw secrets. AI processing and audit retain minimal structured outputs, versions, references, timestamps, and anomalies—not raw resumes, prompts, provider responses, tokens, or passwords.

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

W2-D01–D03 are Efe's recorded design decisions, not evidence that Oğuzhan, Emirhan, or Kaan approved their separate work. Existing historical week reports are left unchanged.

The FR-04 two-stage validation wording is a 14 October analysis clarification for direct GCS upload, not a claim that Efe's previously approved v1.0 baseline or the new v1.0.2 draft has received a separate owner sign-off.

## 5. Review and delivery evidence

Review the models against all eight [use cases](../requirements/USE_CASES.md), the numbered [functional requirements](../REQUIREMENTS.md), the [OpenAPI draft](../../api/openapi.yaml), and the [AI/PDF boundaries](../ai/AI_PDF_BOUNDARIES.md). Planned failing acceptance tests must remain labeled as such.

**Checks performed on 13 October 2026:** `git diff --check` passed. A local script checked all 12 new analysis/report Markdown files for balanced code fences, one Mermaid block per model, and valid relative links; it also parsed `api/openapi.yaml` with PyYAML—all passed. The 10 dedicated diagrams each passed `mermaid.parse` using Mermaid 11 with a temporary jsdom environment outside the repository; their report snapshots match the dedicated sources. The updated UC-02 acceptance test compiled, but `timeout 15s .venv/bin/python -m pytest tests/requirements/test_uc02_applications.py -vv -s` timed out while running the test. The backend currently exposes no application route, so no passing feature behavior is claimed. Parser success does not prove visual layout; a final rendered-diagram review remains for the human reviewer.

**Checks performed on 14 October 2026:** The current `origin/main` decisions were merged into the separate analysis branch without modifying frontend files. All 10 dedicated Mermaid diagrams passed `mermaid.parse` using a temporary Mermaid 11/jsdom 26 installation outside the repository. Their report snapshots, local Markdown links, code fences, and the merged OpenAPI YAML passed static checks; the updated UC-02 test compiled. `timeout 12s .venv/bin/python -m pytest tests/requirements/test_uc02_applications.py -q` timed out (`124`), so no passing application/upload behavior is claimed. The API still lacks post-upload verification and application routes; the diagrams describe requirements, not implemented endpoints. Visual layout and the human-owned PDF conversion remain to be reviewed.

The branch and commit provide source-control evidence only. They do not prove GitHub Project linkage, all-owner review, model rendering, or passing feature tests. The current personnel plan assigns data/API decisions to Efe, workflow rules to Oğuzhan, AI/PDF decisions to Kaan, QA evidence to Umut, and GitHub Project management to Emirhan. Reviewers should link the acceptance evidence to the Project item when access is available; if access remains blocked, record that blocker and notify Emirhan. The human owner handles PDF conversion and external course submission.


## Appendix — Submission Diagrams

These snapshots make the Markdown report self-contained for PDF conversion. The dedicated model files linked in Section 2 are the editable sources and include interpretation notes.

### Domain Model — HireTrack

```mermaid
classDiagram
    direction LR
    class InternalUser {
        id
        email
        active
    }
    class Role {
        name
    }
    class JobRequisition {
        id
        title
        status
        requiredQualifications
        preferredQualifications
    }
    class Candidate {
        id
        contactDetails
    }
    class Application {
        id
        state
        createdAt
    }
    class CandidateAccess {
        purpose
        tokenHash
        expiresAt
        usedAt
    }
    class ResumeMetadata {
        objectKey
        contentType
        sizeBytes
        validationStatus
    }
    class AIProcessing {
        id
        stage
        status
        anomaly
    }
    class CandidateProfile {
        skills
        experience
        education
    }
    class AIAssessment {
        id
        fitRating
        qualificationGaps
        explanation
        uncertainty
        advisoryOnly
    }
    class InterviewAssignment {
        assignedAt
    }
    class Scorecard {
        ratings
        feedback
        submittedAt
    }
    class PipelineTransition {
        fromState
        toState
        reason
        occurredAt
    }
    class NotificationEvent {
        recipient
        deliveryStatus
        occurredAt
    }
    class AuditRecord {
        actorType
        action
        entityReference
        occurredAt
        anomaly
    }

    InternalUser "*" -- "*" Role : assigned
    JobRequisition "1" -- "*" Application : receives
    Candidate "1" -- "*" Application : submits
    Application "1" -- "*" CandidateAccess : scopes
    Application "1" -- "0..1" ResumeMetadata : has validated resume
    Application "1" -- "*" AIProcessing : triggers
    AIProcessing "1" -- "0..1" CandidateProfile : derives
    AIProcessing "1" -- "0..1" AIAssessment : produces
    CandidateProfile "1" -- "0..1" AIAssessment : informs
    Application "1" -- "*" InterviewAssignment : has
    InternalUser "1" -- "*" InterviewAssignment : interviewer
    InterviewAssignment "1" -- "0..1" Scorecard : results in
    Application "1" -- "*" PipelineTransition : records
    InternalUser "1" -- "*" PipelineTransition : initiates
    PipelineTransition "1" -- "0..1" NotificationEvent : may trigger
    Application "1" -- "*" AuditRecord : referenced by
```

### Preliminary E-R Model — HireTrack

```mermaid
erDiagram
    INTERNAL_USER {
        string id PK
        string email
        string password_hash
        boolean active
    }
    ROLE {
        string name PK
    }
    USER_ROLE {
        string user_id PK, FK
        string role_name PK, FK
    }
    JOB_REQUISITION {
        string id PK
        string title
        string description
        string location
        string employment_type
        string status
    }
    QUALIFICATION {
        string id PK
        string job_id FK
        string kind
        string description
    }
    CANDIDATE {
        string id PK
        string full_name
        string email
        string phone
    }
    APPLICATION {
        string id PK
        string job_id FK
        string candidate_id FK
        string state
        datetime created_at
    }
    CANDIDATE_ACCESS {
        string id PK
        string application_id FK
        string purpose
        string token_hash
        datetime expires_at
        datetime used_at
    }
    RESUME_METADATA {
        string id PK
        string application_id FK
        string object_key
        string content_type
        integer size_bytes
        string validation_status
    }
    AI_PROCESSING {
        string id PK
        string application_id FK
        string stage
        string status
        string model_version
        string anomaly
    }
    CANDIDATE_PROFILE {
        string id PK
        string processing_id FK
        string skills
        string experience
        string education
    }
    AI_ASSESSMENT {
        string id PK
        string processing_id FK
        string profile_id FK
        string profile_summary
        string qualification_gaps
        string explanation
        number fit_rating
        string uncertainty
        boolean advisory_only
    }
    INTERVIEW_ASSIGNMENT {
        string id PK
        string application_id FK
        string interviewer_id FK
        datetime assigned_at
    }
    SCORECARD {
        string id PK
        string assignment_id FK
        string ratings
        string feedback
        datetime submitted_at
    }
    PIPELINE_TRANSITION {
        string id PK
        string application_id FK
        string actor_user_id FK
        string from_state
        string to_state
        datetime occurred_at
    }
    NOTIFICATION_EVENT {
        string id PK
        string transition_id FK
        string recipient_reference
        string delivery_status
        datetime occurred_at
    }
    AUDIT_RECORD {
        string id PK
        string actor_type
        string actor_reference
        string entity_type
        string entity_id
        string action
        datetime occurred_at
        string anomaly
    }

    INTERNAL_USER ||--o{ USER_ROLE : holds
    ROLE ||--o{ USER_ROLE : grants
    JOB_REQUISITION ||--o{ QUALIFICATION : specifies
    JOB_REQUISITION ||--o{ APPLICATION : receives
    CANDIDATE ||--o{ APPLICATION : submits
    APPLICATION ||--o{ CANDIDATE_ACCESS : scopes
    APPLICATION ||--o| RESUME_METADATA : links
    APPLICATION ||--o{ AI_PROCESSING : triggers
    AI_PROCESSING ||--o| CANDIDATE_PROFILE : derives
    AI_PROCESSING ||--o| AI_ASSESSMENT : produces
    CANDIDATE_PROFILE ||--o| AI_ASSESSMENT : informs
    APPLICATION ||--o{ INTERVIEW_ASSIGNMENT : has
    INTERNAL_USER ||--o{ INTERVIEW_ASSIGNMENT : receives
    INTERVIEW_ASSIGNMENT ||--o| SCORECARD : yields
    APPLICATION ||--o{ PIPELINE_TRANSITION : undergoes
    INTERNAL_USER ||--o{ PIPELINE_TRANSITION : initiates
    PIPELINE_TRANSITION ||--o| NOTIFICATION_EVENT : triggers
    APPLICATION |o--o{ AUDIT_RECORD : may_reference
    JOB_REQUISITION |o--o{ AUDIT_RECORD : may_reference
    INTERNAL_USER |o--o{ AUDIT_RECORD : may_act
```

### UC-01 — Create and Publish a Job Requisition

```mermaid
flowchart TD
    A["Recruiter submits requisition details and qualifications"] --> B{"Authenticated recruiter?"}
    B -- "No credentials" --> C["Return 401"]
    B -- "Insufficient role" --> D["Return 403"]
    B -- Yes --> E{"Required fields valid?"}
    E -- No --> F["Return 422 with field errors"]
    E -- Yes --> G["Save draft requisition and audit creation"]
    G --> H["Recruiter requests publication"]
    H --> I{"Authorized and publishable?"}
    I -- No --> J["Reject request; draft remains unchanged"]
    I -- Yes --> K["Set status to published and audit publication"]
    K --> L["Published-jobs listing exposes requisition and retained qualifications"]
```

### UC-02 — Submit an Application and PDF Resume

```mermaid
flowchart TD
    A["Candidate selects a published job and submits contact details"] --> B{"Job published and fields valid?"}
    B -- No --> C["Return 404 or 422; create no application"]
    B -- Yes --> D["Create application in Applied; return one-time upload secret; audit without secret"]
    D --> E["Candidate separately requests upload target with application-scoped secret"]
    E --> F{"Secret valid for this application?"}
    F -- Missing or expired --> G["Return 401; retain application"]
    F -- Wrong application --> H["Return 404; retain application"]
    F -- Yes --> I{"Declared PDF type and size valid?"}
    I -- No --> J["Return 422; retain application"]
    I -- Yes --> K["Return short-lived GCS upload target"]
    K --> L["Candidate uploads PDF to GCS"]
    L --> M{"Received PDF bytes pass validation?"}
    M -- No --> N["Do not link or process invalid file; retain application"]
    M -- Yes --> O["Link secure resume metadata; audit acceptance"]
    O --> P["Start asynchronous text extraction"]
    P --> Q{"Extraction succeeds?"}
    Q -- No --> R["Record failed processing and visible anomaly; retain application"]
    Q -- Yes --> S["Record result for advisory AI pipeline"]
    D --> T["Later: candidate requests own-status access"]
    T --> U["Return uniform 202; email one-time code only if application and email match"]
    U --> V["Candidate exchanges code for application-scoped read token"]
    V --> W{"Code valid for this application?"}
    W -- No --> X["Return 401; disclose no application details"]
    W -- Yes --> Y["Return short-lived own-read token"]
    Y --> Z["Candidate reads minimal own status; no AI assessment while visibility is undecided"]
```

### UC-03 — View an AI-Assisted Assessment

```mermaid
flowchart TD
    A["Processing service extracts minimal profile and compares job criteria"] --> B{"Processing outcome?"}
    B -- Failed --> C["Record failed status and safe anomaly reference"]
    B -- Uncertain --> D["Record advisory assessment with uncertainty"]
    B -- Completed --> E["Record advisory assessment, gaps, rating, and versions"]
    C --> F["Recruiter requests application assessment"]
    D --> F
    E --> F
    F --> G{"Authenticated and authorized for application?"}
    G -- No --> H["Return 401 or 403; disclose no assessment"]
    G -- Yes --> I{"Current processing status?"}
    I -- Pending --> J["Return pending status"]
    I -- Failed --> K["Show failure and anomaly; retain application"]
    I -- Completed or uncertain --> L["Show linked advisory result, gaps, and uncertainty"]
    J --> M["Audit assessment access"]
    K --> M
    L --> M
```

### UC-04 — Perform a Human-Controlled Pipeline Transition

```mermaid
flowchart TD
    A["Actor requests target state and optional reason"] --> B{"Authenticated human recruiter or hiring manager?"}
    B -- "No credentials" --> C["Return 401"]
    B -- "Administrator, interviewer, candidate, or service" --> D["Return 403; no transition"]
    B -- Yes --> E{"Application exists and hiring manager is relevant?"}
    E -- No --> F["Return 403 or 404; no transition"]
    E -- Yes --> G{"Transition permitted by workflow rules?"}
    G -- No --> H["Return 422; state unchanged"]
    G -- Yes --> I["Persist new state with human actor, time, and optional reason"]
    I --> J["Append transition audit record"]
    J --> K{"Candidate notification relevant?"}
    K -- Yes --> L["Create safe notification event for UC-08"]
    K -- No --> M["Return updated application"]
    L --> M
```

### UC-05 — Assign an Interviewer and Submit a Scorecard

```mermaid
flowchart TD
    A["Recruiter selects application and interviewer"] --> B{"Authorized and in Technical Interview?"}
    B -- No --> C["Return 403 or 422; no assignment"]
    B -- Yes --> D["Persist assignment and audit it"]
    D --> E["Interviewer opens assigned scorecard"]
    E --> F{"Authenticated and assigned to this application?"}
    F -- No --> G["Return 401 or 403"]
    F -- Yes --> H["Interviewer submits ratings and written feedback"]
    H --> I{"Required fields valid?"}
    I -- No --> J["Return 422; no scorecard submitted"]
    I -- Yes --> K["Save scorecard with interviewer and submission time; audit"]
    K --> L["Recruiter or relevant hiring manager requests review"]
    L --> M{"Reviewer in authorized scope?"}
    M -- No --> N["Return 403"]
    M -- Yes --> O["Show ratings, feedback, interviewer, and time"]
```

### UC-06 — Filter Applications Within Authorized Scope

```mermaid
flowchart TD
    A["Actor requests applications with optional job and state filters"] --> B{"Valid authentication?"}
    B -- No --> C["Return 401"]
    B -- Yes --> D{"Recruiter or hiring manager?"}
    D -- No --> E["Return 403"]
    D -- Yes --> F{"Filter values valid?"}
    F -- No --> G["Return 422"]
    F -- Yes --> H["Apply role and application-scope restrictions first"]
    H --> I["Apply job and state filters to authorized set"]
    I --> J["Return matching applications and active filters"]
```

### UC-07 — Administer Users and Role Assignments

```mermaid
flowchart TD
    A["Administrator creates a user or submits a role-assignment change"] --> B{"Authenticated administrator?"}
    B -- "No credentials" --> C["Return 401"]
    B -- "Other role" --> D["Return 403"]
    B -- Yes --> E{"User, role, and input valid?"}
    E -- "Unknown user or role" --> F["Return 404"]
    E -- "Invalid input" --> G["Return 422"]
    E -- Yes --> H["Persist user or role assignment"]
    H --> I["Append audit record with actor, action, affected user, and time"]
    I --> J["Return updated user and roles"]
```

### UC-08 — Send a Status-Change Notification

```mermaid
flowchart TD
    A["Successful human transition from UC-04"] --> B{"Candidate notification relevant?"}
    B -- No --> C["No notification event required"]
    B -- Yes --> D["Create event with transition, recipient, time, and pending status"]
    D --> E["Build candidate-safe message without AI internals"]
    E --> F["Dispatch through configured provider"]
    F --> G{"Delivery succeeded?"}
    G -- Yes --> H["Mark sent and retain delivery/audit reference"]
    G -- No --> I["Mark failed or retryable and record anomaly"]
    H --> J["Keep completed pipeline transition"]
    I --> J
```
