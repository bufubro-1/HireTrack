# HireTrack — Software Design Report

**Task:** SDD-01 / DEL-01 · [Issue #68](https://github.com/bufubro-1/HireTrack/issues/68)
**Prepared:** 10 November 2026 · **Revised:** 14 November 2026 · **Version:** 1.3 review draft
**Coordinator:** Efe Emin Uzundemir, Project Manager
**Review:** [PR #62](https://github.com/bufubro-1/HireTrack/pull/62) · TA approval pending

The report covers architecture, module responsibilities, use-case interactions
and non-functional design. Efe Emin Uzundemir approved the AWS-MVP-01 and
SDD-D01 target designs on 10 November. [Decision attribution](../decisions.md#sdd-review-01--decision-attribution--14-november-2026)
names each domain owner and distinguishes required approval from recorded
approval. Target design is separate from implemented behavior and live acceptance.

## Contents

1. [Purpose, scope and sources](#1-purpose-scope-and-sources)
2. [Implementation baseline and conventions](#2-implementation-baseline-and-design-conventions)
3. [Architecture](#3-architecture)
4. [Static design — module class diagrams](#4-static-design)
5. [Dynamic design — use-case sequences](#5-dynamic-design-and-use-case-traceability)
6. [Non-functional decisions and tools](#6-non-functional-design-decisions-and-tools)
7. [Decision ownership and remaining verification](#7-accepted-decisions-and-remaining-verification)
8. [Verification record](#8-verification-and-handoff)

## Figure Index

Each figure has an embedded PNG preview, a full-size SVG and its editable
PlantUML source. Open the SVG for zooming; source links support model changes.

| Figures | Design view | Report section |
|---|---|---|
| 1–2 | Components and deployment | [Architecture](#3-architecture) |
| 3–5 | Recruitment, AI/PDF and conceptual domain | [Static design](#4-static-design) |
| 6 | Workflow | [Workflow types](#44-workflow-module) |
| 7 | Interview and scorecard versions | [Interview/scorecard types](#45-interview-and-scorecard-module) |
| 8 | Storage protocol and S3 adapter | [Storage types](#46-storage-module) |
| 9 | Worker claims and extraction | [Worker types](#47-worker-module) |
| 10–17 | UC-01–UC-08 sequences | [Dynamic design](#5-dynamic-design-and-use-case-traceability) |

## 1. Purpose, Scope and Sources

HireTrack is an AI-assisted applicant tracking system. Its design supports job
requisitions, candidate applications and PDF resumes, advisory qualification
assessments, human-controlled recruitment stages, interview scorecards,
notifications, internal roles, and auditability. AI assists human judgement;
it never initiates a pipeline transition, issues an offer, or rejects a candidate.

This report delivers architectural, static, and dynamic models required by the
[syllabus](syllabus.md). It covers all eight use cases rather than the announcement's
minimum 30%. Editable models live in [dedicated design folders](../design/README.md),
and their rendered images are embedded below. Existing requirements-analysis
DFDs and historical exports are preserved; a DFD is not a sequence diagram.

| Source | Authority and use in this report |
|---|---|
| [Charter](CHARTER.md) | Product scope, technology direction, human decision boundary and team responsibilities |
| [Requirements](../REQUIREMENTS.md) | FR-01–FR-18, NFR-01–NFR-09 and role baseline; pending reviews remain pending |
| [Use cases](../requirements/USE_CASES.md) | UC-01–UC-08 goals, main flows, failures and acceptance criteria |
| [Analysis](../ANALYSIS.md) and [OpenAPI](../../api/openapi.yaml) | Target data boundaries and contracted API operations; specifications are not runtime evidence |
| [Decision queue](../decisions.md) and [AWS transition](../architecture/AWS_TRANSITION.md) | Open owners, provider migration, approval and live acceptance gates |
| [AI decisions](../reports/kaan/WEEK_02_DECISIONS.md) and [assessment schema](../ai/PROFILE_ASSESSMENT_SCHEMA.md) | Data minimization, structured output, uncertainty, retry and advisory scoring |

The course announcement sets **11 November 2026** for the PR/reviewer step
and **15 November 2026** for PDF submission. Submission approval and PDF/Learn
receipt are separate deliverable evidence; neither is established by this report.

## 2. Implementation Baseline and Design Conventions

The original architecture, recruitment/AI models and sequence descriptions use
code baseline `65c4a52cde367199fc836bb3ec6e2555bd6946b7` (10 November).
Their implementation statements describe that dated snapshot. Sections 4.4–4.7
add module-level static inspection of verified `main`
[`a6dc0c6`](https://github.com/bufubro-1/HireTrack/commit/a6dc0c6365a09fb2736b0ecafc69196f4d704331)
(13 November), with pinned code links. They show later module types without
claiming the entire original baseline was revalidated or live-deployed.
The deployment view incorporates [AWS-REGION-01](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/docs/decisions.md#aws-region-01--confirmed-stockholm-staging-region):
Efe Emin Uzundemir confirmed Stockholm (`eu-north-1`) on 13 November,
superseding the original Frankfurt (`eu-central-1`) selection. Other deployment
choices are unchanged; the model remains a design, not live-resource evidence.

| Area | Inspected code evidence | Boundary |
|---|---|---|
| HTTP application | [main.py](../../backend/app/main.py), [recruitment.py](../../backend/app/recruitment.py), [config.py](../../backend/app/config.py) | FastAPI routing, health, CORS, JWT login/current user, user/role management and requisition/public-job operations exist. Live deployment is unverified. |
| Frontend | [frontend README](../../frontend/README.md), [auth.ts](../../frontend/src/auth.ts), [requisitions.ts](../../frontend/src/requisitions.ts) | React/Vite contains live authentication/requisition paths and separate demo journeys. Application, interview and assessment UI concepts do not establish working backend integration. |
| AI/PDF | [AI modules](../../backend/app/ai/) | Extraction, masking, schemas, scoring, provider protocol/mock, retry, attempt and audit builders exist. A hosted provider, durable processing persistence and HTTP integration are not thereby implemented. |
| Persistence | [recruitment.py](../../backend/app/recruitment.py), [target data model](../analysis/data/ER_MODEL.md) | Current users/requisitions are MongoDB documents and retain embedded `_audit` entries. Dedicated application/audit/processing collections and their integration remain target design. |
| Delivery | [CI](../../.github/workflows/ci.yml), [staging workflow](../../.github/workflows/deploy-staging.yml) | Backend/frontend CI is configured. The staging workflow remains GCP-specific; AWS deployment is not verified. |

“Implemented” means statically present at the baseline, not tested afresh or
accepted in staging. “Target” identifies intended behavior; “OPEN” identifies
an unresolved owner decision. Logical participants in sequence diagrams are
responsibilities, not an instruction to add microservices, queues, classes,
dependencies, or uncontracted HTTP routes. Selected fields and operations are
shown for readability rather than as exhaustive generated API documentation.

## 3. Architecture

### 3.1 Component and Interface Design

![Component architecture showing current code and target integrations](../design/rendered/COMPONENT_ARCHITECTURE.png)

*Figure 1. Components and implementation boundaries. [PlantUML source](../design/arch/COMPONENT_ARCHITECTURE.puml). [Full-size SVG](../design/rendered/COMPONENT_ARCHITECTURE.svg).*

The current backend is one FastAPI application with a recruitment router and
Python AI/PDF modules. The design documents these existing boundaries instead
of introducing independently deployed services. AWS-MVP-01 adds a target worker
process/container using the same codebase and durable MongoDB job records on
the same EC2 host. The browser uses `/v1` JSON
APIs; protected operations require server-side authentication and authorization.
PyMongo accesses MongoDB. Direct PDF upload, processing orchestration,
assessment reads, workflow, scorecards and notifications require integration.

| Interface | Contract / responsibility | Design constraint |
|---|---|---|
| Staff browser → API | JWT login, current user, requisitions and administration; future protected application operations | Client role checks aid navigation; server role/resource checks enforce security. |
| Candidate browser → application/upload API | Create application, initiate upload, complete verified upload | Application ID alone grants no upload permission; separate scoped secrets bind application and object. |
| Browser → private storage | Direct PDF upload with returned target and headers | Private, create-only and integrity-preserving behavior must survive AWS adaptation. |
| Backend → storage | Verify actual object bytes before linking metadata and processing | Declared MIME, size or checksum alone are insufficient; extraction must read the same verified object. |
| Processing → AI provider | Structured profile/criteria through the provider protocol | Current provider implementation is a deterministic mock; no real candidate data may reach the synthetic-only provider configuration. |
| Human transition → notification | Eligible candidate-safe status event | Human authority is checked before state mutation; delivery failure does not reverse the change. |

PDF bytes belong in private object storage; MongoDB keeps application data,
verified object metadata, structured results, stage state, and audit references.
Candidate contact is embedded in an application rather than duplicated in a
new candidate-account collection. Target collection boundaries are documented
in the existing E-R model; conceptual classes below do not create collections.

### 3.2 Target Deployment

![Accepted EC2 public-IP demo deployment with retained GCP Atlas](../design/rendered/TARGET_DEPLOYMENT.png)

*Figure 2. Target deployment, not evidence of live resources. [PlantUML source](../design/arch/TARGET_DEPLOYMENT.puml). [Full-size SVG](../design/rendered/TARGET_DEPLOYMENT.svg).*

Efe Emin Uzundemir (Project Manager) approved [AWS-MVP-01](../architecture/AWS_TRANSITION.md#aws-mvp-01--accepted-course-demo-design--10-november-2026)
after reporting **USD 160 in AWS credits**, intermittent classroom/demo use,
and an existing Atlas cluster on **GCP Belgium (`europe-west1`)**. The later
clarification explicitly selects access through an **AWS public IP**. The
credit balance, covered services and expiry have not been independently checked.

| Design decision | Selected direction | Rationale / tradeoff |
|---|---|---|
| Compute | One Docker-based EC2 host in Stockholm, `eu-north-1` (AWS-REGION-01); initial 2 vCPU / 4 GiB candidate | Small course deployment with limited setup. Exact instance SKU and capacity need rehearsal/cost validation. One host is a shared failure domain. |
| Frontend | Serve built React/Vite files on that EC2 host at `/`, with API at `/v1` | Matches self-hosting and avoids a separate Amplify or CloudFront deployment. Requires SPA fallback and same-origin API configuration. |
| Access / HTTPS | Public AWS IP, with publicly trusted IP certificate and automatic renewal; no purchased domain required | Supports the chosen demo address. Exact stable-IP allocation, reverse proxy/ACME tooling and intermittent-host renewal must be tested. |
| PDF storage | Private versioned S3 with direct, scoped, create-only upload; persist verified VersionId | Keep PDF bytes outside the host/database and process the exact verified version. SDD-D01 grant durations and integrity checks appear in §3.3; GCS contract alignment remains pending. |
| Worker / recovery | Durable MongoDB job records and a separate worker on the same EC2 host | Avoids a new queue service at demo scale. Atomic registration/claiming, lease/reclaim and idempotency require implementation; an in-memory background task is insufficient. |
| Secrets | Parameter Store `SecureString`, accessed with scoped runtime identity | Fits a small demo secret set. IAM/KMS delivery and rotation details need security review. |
| Database / network | Retain GCP Belgium Atlas; TLS, scoped DB identity and server-IP allowlist | Avoids migration work. Measure cross-cloud latency and verify any plan-dependent transfer charges; cross-cloud VPC peering is not assumed. |
| Release | GitHub Actions with OIDC, ECR and version-identifiable container images | Preserve common frontend/backend source revision and known rollback version. SDD-D01 selects ECR; trust policy, workflow and live rollback validation remain pending. |
| Operation / budget | Run for classroom/rehearsal windows using the PM-reported USD 160 credit | No continuous availability promise. Estimate retained disk/IP/storage/log/transfer costs and confirm credit eligibility before provisioning. |

Public-IP access does not remove the TLS requirement. Let's Encrypt supports
public-IP certificates, but compatible tooling and automatic short-lived renewal
must be configured. A default local/self-signed IP certificate is not equivalent
to browser-trusted HTTPS. [IP certificate availability](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability),
[reverse-proxy IP certificate defaults](https://caddyserver.com/docs/automatic-https).

The same-origin entry point serves `/` and proxies `/v1`; private API/container
ports are not the public browser endpoint. Direct S3 upload still needs bucket
CORS for the actual browser origin. A future deployment must verify HTTPS, SPA
deep links, scoped Atlas access, secret isolation, startup after a stopped
period, worker recovery and rollback. Stopping EC2 leaves retained-resource
charges such as EBS and allocated public IP to manage.
[EC2 stop billing](https://aws.amazon.com/ec2/faqs/),
[public IPv4 pricing](https://aws.amazon.com/vpc/pricing/).

These choices supersede earlier AWS alternatives for this demo. SDD-D01 also
selects SES sandbox and CloudWatch Logs with 14-day retention. Atlas remains in
GCP Belgium; AI uses fixed Gemini model IDs and synthetic-only data (§3.3).
Human hiring authority is preserved; DocumentDB, Bedrock and an additional queue
service are not selected.

The retained upload contract is explicitly GCS-specific: its signed headers
and object generations cannot be relabelled as AWS behavior. Diagrams use
provider-independent storage responsibilities while preserving this contract
gap. Future AWS OIDC and IAM settings require live verification. An HTTP 200
health response alone is insufficient: deployment acceptance requires
`status=ok` and `database.status=connected` as well as the relevant live checks.

### 3.3 Accepted Behavior and Data Design — SDD-D01

Efe Emin Uzundemir's [dated target-design acceptance](../decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026)
selects the following behavior. These are design rules to review and implement,
not results of runtime testing or edits to existing source contracts.

#### Human Workflow and Role Scope

| Current state | Allowed target states |
|---|---|
| Applied | Screened, Rejected |
| Screened | Technical Interview, Rejected |
| Technical Interview | Offer, Rejected |
| Offer | None |
| Rejected | None |

These are six allowed and nineteen denied state pairs. Only an authorized
human initiates a transition; no AI result, scorecard or processing failure
starts one. There is no skipping, reversal or reopening. Replaying the same
operation produces no second change/audit/notification. A competing update
against a changed state has target response `409`; an invalid pair is `422`.
The `409` behavior is approved target design, still absent from the retained
transition OpenAPI contract; request correlation/replay wire fields need later
contract alignment. No automatic score threshold is introduced.

| Actor | Target authority |
|---|---|
| Recruiter | Manage organization jobs/applications and initiate allowed transitions; sole role allowed to assign/reopen interviewer scorecards. |
| Hiring manager | Read the single organization's applications; transition only applications whose job explicitly assigns that manager responsibility. |
| Interviewer | Assignment-scoped application access and own scorecard submission; no pipeline transitions. |
| Administrator | User/role management and audited administrative reads; no pipeline transitions. |
| Candidate | Verified own-status read; no AI profile, score, gap, stage or anomaly disclosure. |

Role and job-responsibility relationships are resolved server-side. Organization
read visibility does not confer transition permission. This PM-approved target
resolves the earlier UC-05 assignment conflict; it does not retroactively amend
requirements or claim Oğuzhan/QA review.

Scorecards use four fixed criteria: `technical_knowledge`, `problem_solving`,
`solution_reasoning`, and `technical_communication`. Each requires an integer
rating from 1 through 5 and short written justification. Drafts are editable;
submitted versions are immutable. Recruiter-authorized reopening creates a new
version linked to the preserved previous submission. No aggregate score or
automatic hiring rule is added. Fixed criteria avoid a new criterion-editor
feature for the demo; job-specific configurability is deferred.
Every save, submit, review and reopen request independently authenticates and
checks current role/resource/assignment and version authority before reading
or mutating the scorecard; prior requests grant no continuing authorization.

#### Verified Upload and Durable Work

Use a unique S3 key, signed create-only condition and bucket versioning. The
backend verifies actual size (at most 5,000,000 bytes), MIME, `%PDF-` signature
and SHA-256, then retains the exact verified VersionId. The worker reads that
same version; an ETag is not substituted for SHA-256. Repeated valid completion
reuses the original processing intent rather than starting another run.

| Grant | Accepted duration / binding |
|---|---|
| Upload-start secret | 30 minutes from successful application creation; application-scoped |
| Presigned upload URL | 10 minutes from initiation; scoped object and signed headers |
| Completion token | 15 minutes from initiation; application and intended upload identity |
| Own-status email code | 10 minutes from issue, at most 5 incorrect attempts, single-use |
| Own-read candidate token | 15 minutes from exchange; only that application's minimal status |

Secrets/codes/tokens are retained as hashes, never logged or exposed in URLs.
The presigned URL remains transient and is not a single-use authorization
mechanism. Scope, expiry and verified-object identity are independently checked.
The S3 design still needs replacement wire definitions for the retained GCS
headers/generation fields; no API file is changed in this task.

Persist the verified reference and pending work intent in one atomic write to
the owning application document. A separate worker takes a renewable, time-bound
claim, periodically refreshes it and writes only while it owns the current claim.
Expired work can be reclaimed; stale workers cannot overwrite a new owner's
result. Stable run identity prevents duplicate processing results. Claim timing
and concrete stored/wire schemas remain implementation details. Bounded
stage-retry rules are implemented in `processing.py` and `runner.py`; integration
with the lease-based `resume_processing.py` worker is planned and remains
unverified. Visible uncertainty rules remain unchanged.

Human transitions similarly write state and audit/notification intents together
in the owning document. Dispatchers materialize canonical audit and notification
records using stable event IDs. This outbox design avoids a state change with
silently lost audit/notification intent. It uses MongoDB single-document atomicity
rather than assuming separate collection writes are atomic.
[MongoDB atomicity](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/).

#### Notification, Audit and Retention

Create one notification event per successful allowed human transition. Use
Amazon SES sandbox with verified sender and demo recipients; email-address
identities allow this restricted demo without purchasing a domain. This is not
unrestricted delivery to arbitrary applicants. Messages contain only status
and safe tracking information, never AI rationale or scorecard feedback.
[SES email identities](https://docs.aws.amazon.com/ses/latest/dg/creating-identities.html),
[sandbox boundary](https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html).

Allow at most two retries after an initial send attempt, only when non-acceptance
is known. Ambiguous provider acceptance is visible and held for human
reconciliation, not blindly resent. Provider acceptance and confirmed delivery
are distinct; no exactly-once external-delivery guarantee is claimed. Delivery
failure never reverses the completed human transition.
Persist send-attempt start before contacting SES. On recovery, an unfinished
send attempt is classified as unknown and held for human reconciliation, so a
crash between provider acceptance and outcome persistence does not cause an
automatic duplicate send. Manual reconciliation does not assert successful
delivery without evidence.

Use separate append-only `audit_records` as the target canonical query source.
Embedded outbox entries are delivery intents; existing embedded `_audit` history
is preserved. Normal operations cannot edit canonical audit. Retain only
actor/action/time/entity, safe references, versions and anomaly codes. No raw
resume text, prompts, credentials or provider responses belong in audit.

Delete synthetic application data 30 days after the final course demo, including
PDF versions, profiles, embeddings, scorecards and related notification/audit
data. Record the final-demo date before scheduling cleanup. Course documents and
sanitized test evidence remain separate. This authorized retention deletion is
distinct from ordinary audit editing; no real-candidate retention policy or
deletion execution is approved here. Operational CloudWatch logs have a separate
14-day retention period.

#### AI Versions, Release and Quality Targets

`gemini-3.6-flash` and text embedding `gemini-embedding-001` are target model IDs,
conditional on verification of project-account access/free-quota eligibility,
the current embedding model ID, and Turkish/English adequacy using synthetic
resumes with a real adapter. Keep all provider use synthetic-only. Record
model/prompt/schema versions per run and embedding-model version when applicable.
These targets are not final model choices or evidence of a working adapter or a
quality benchmark.
[Gemini model catalog](https://ai.google.dev/gemini-api/docs/models),
[embedding models](https://ai.google.dev/gemini-api/docs/embeddings).

Every reanalysis creates a new run/assessment version, preserving prior results.
Default display is the last successful assessment with its date/version and the
separate status of any newer failed/pending run. Never present an old result as
new or fabricate a rating when evidence is absent. `score_v1`, advisory-only
output and visible uncertainty remain unchanged.

ECR is the selected image registry; CloudWatch Logs retains sanitized operational
logs for 14 days. Provision the first administrator through a one-time management
command, without a public signup route or default password. The metadata API
target is **p95 <= 1 second with 10 concurrent users over 5 minutes**, to be
measured using k6; AI stage timing is measured separately. These are approved
design choices and an unmeasured acceptance target, not implemented controls.

## 4. Static Design

### 4.1 Implemented Recruitment Types

![Actual recruitment request types and Python module operations](../design/rendered/RECRUITMENT_TYPES.png)

*Figure 3. Pydantic types and module dependencies. [PlantUML source](../design/class/RECRUITMENT_TYPES.puml). [Full-size SVG](../design/rendered/RECRUITMENT_TYPES.svg).*

`UserCreate` extends `RoleAssignment`; requisition models reference nested
`QualificationSet` data. Validators constrain roles, required text and password
byte length. These are request/data models, not ORM entities. The diagram
marks `recruitment.py` as a module because its route/authorization operations
are functions, not methods on an implemented service class.

Current authentication verifies HS256 JWT signatures and required claims,
then reloads an active user's roles from MongoDB. Current login tokens expire
after 15 minutes. Only an administrator manages users/roles; recruiter and
administrator identities can manage requisitions. Those permissions do not
grant administrators pipeline-transition authority.

### 4.2 Implemented AI/PDF Types

![Actual AI profile, provider, processing and result types](../design/rendered/AI_PROCESSING_TYPES.png)

*Figure 4. Selected AI/PDF types. [PlantUML source](../design/class/AI_PROCESSING_TYPES.puml). [Full-size SVG](../design/rendered/AI_PROCESSING_TYPES.svg).*

`AiProvider` is a structural protocol; `MockProvider` supplies deterministic
synthetic behavior. Strict Pydantic profile/criterion models validate structured
output. `ProcessingAttempt` is immutable: starting/finishing returns new values,
and a retry creates a new attempt. `run_stage` collects attempts and sanitized
audit events in `StageOutcome`; this is not durable database storage.

`extract_text` uses PyMuPDF. The current byte-validation helper checks length
and `%PDF-` signature; it does not implement remote storage MIME/checksum or
object-version verification. Those belong to the target upload integration.
Extraction processes at most 10 pages and 30,000 text characters. Parse/no-text
failures and truncation are represented explicitly rather than fabricated
success. The transient text in `ExtractionResult` must not be copied to audit.

`score_criteria` computes `score_v1`: known required/preferred criterion means
use weights 0.7/0.3 when both exist, or the available group alone. All-unknown
criteria produce no rating. Unknown required criteria at a share of at least
0.5 mark uncertainty (falling back to all criteria if none are required).
These existing code constants describe advisory behavior, not hiring thresholds.

### 4.3 Target Domain Responsibilities

![Conceptual target domain relationships and storage boundaries](../design/rendered/TARGET_DOMAIN.png)

*Figure 5. Target domain entities, not implemented Python classes. [PlantUML source](../design/class/TARGET_DOMAIN.puml). [Full-size SVG](../design/rendered/TARGET_DOMAIN.svg).*

Applications connect jobs, verified resumes, processing attempts and advisory
results. Interview assignments control access to scorecards. Notifications
refer to human transitions; audit records identify human/service actors,
related entities, safe references and versions. Resume references show possible
history, not an approved multiple-active-resume policy. SDD-D01 defines role assignment, immutable submitted scorecard versions,
version-bound resumes and canonical audit. Their concrete persistence wiring
remains implementation work; these classes do not claim existing Python types.

### 4.4 Workflow Module

![Workflow request types, atomic operations and notification intents](../design/rendered/WORKFLOW_TYPES.png)

*Figure 6. Human-controlled transitions and atomic mutation boundaries. [Full-size SVG](../design/rendered/WORKFLOW_TYPES.svg) · [PlantUML source](../design/class/WORKFLOW_TYPES.puml).*

`TransitionInput` extends `OperationInput` with expected and target states.
Module functions authenticate the human actor, enforce recruiter/assigned-manager
scope, check the six allowed transitions and use actor-bound replay plus a
revision-conditional write. Application state, audit and pending notification
intent are written together. Embedded documents are labelled separately from
Python classes; these routes do not send email or permit AI transitions.

Inspected code: [application_workflow.py](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/backend/app/application_workflow.py),
[workflow_operations.py](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/backend/app/workflow_operations.py).

### 4.5 Interview and Scorecard Module

![Interview assignment schemas, draft criteria and immutable scorecard versions](../design/rendered/INTERVIEW_SCORECARD_TYPES.png)

*Figure 7. Assignment and scorecard schemas, operations and version relationships. [Full-size SVG](../design/rendered/INTERVIEW_SCORECARD_TYPES.svg) · [PlantUML source](../design/class/INTERVIEW_SCORECARD_TYPES.puml).*

Recruiters assign interviewers and responsible managers. Assigned interviewers
create/edit drafts and submit all four criteria, each with an integer rating
from 1 to 5 and a non-empty justification. Submitted versions are immutable;
recruiter-authorized reopening appends a draft linked to the previous version.
Server authorization and assignment checks apply on each request. Scorecards
are embedded dictionaries in the application, not independent ORM classes.

Inspected code: [interview_workflow.py](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/backend/app/interview_workflow.py).

### 4.6 Storage Module

![ResumeStore protocol, S3 adapter, upload target and stored version types](../design/rendered/STORAGE_TYPES.png)

*Figure 8. Storage abstraction, immutable transfer types and sanitized failure boundary. [Full-size SVG](../design/rendered/STORAGE_TYPES.svg) · [PlantUML source](../design/class/STORAGE_TYPES.puml).*

`ResumeStore` defines upload-target creation, exact-version reads and
version-specific deletion. `S3ResumeStore` structurally implements that protocol
using an injected client. `UploadTarget` carries the signed URL, required headers
and expiry; `StoredResume` carries a version, MIME and bounded bytes for
verification. Provider failures become `StorageUnavailable`. These types do not
establish live SDK wiring, bucket policies, IAM, CORS or a retention scheduler.

Inspected code: [resume_storage.py](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/backend/app/resume_storage.py).

### 4.7 Worker Module

![Extraction worker functions, durable claim metadata and transient extraction result](../design/rendered/WORKER_TYPES.png)

*Figure 9. Extraction-worker dependencies and persisted claim/attempt shapes. [Full-size SVG](../design/rendered/WORKER_TYPES.svg) · [PlantUML source](../design/class/WORKER_TYPES.puml).*

`process_one_resume` claims pending or interrupted work, reads the recorded
object version, rechecks integrity and extracts text. `renew_lease` extends
only live ownership within a maximum runtime. Recovery keeps the logical run ID
and records safe attempt metadata. Result persistence checks the lease ID and
processing status; a strict unexpired-lease predicate at commit is still a target
requirement. Raw text and parser exception strings are not stored in audit.
This inspected worker performs extraction only: connecting masking, hosted AI,
assessment publication and stage retries remains separate integration work.

Inspected code: [resume_processing.py](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/backend/app/resume_processing.py),
[pdf_extraction.py](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/backend/app/ai/pdf_extraction.py).

## 5. Dynamic Design and Use-Case Traceability

Every use case has its own sequence diagram: **8/8 = 100% design coverage**.
This percentage does not indicate feature completeness, runtime success, or
automated test coverage. Target diagrams specify the intended interaction
order while keeping incomplete integrations and owner decisions visible.

| Use case | Requirements | Baseline status and principal failure paths |
|---|---|---|
| UC-01 | FR-01, FR-02, FR-16, FR-18 | API exists; validation, identity, role, publication and database failures. |
| UC-02 | FR-03–FR-05, FR-18 | Target API/storage integration; invalid scope/secrets/metadata/bytes, storage failure, repeated completion and extraction anomalies. |
| UC-03 | FR-06–FR-08, FR-18, NFR-06 | AI modules exist; read/persistence integration is target; denied scope, missing result, pending/failed/uncertain processing. |
| UC-04 | FR-09–FR-11, FR-15, FR-18 | Target; accepted state/role/replay/outbox design, with conflict and negative authorization tests pending. |
| UC-05 | FR-12–FR-14, FR-16, FR-18 | Target; accepted recruiter assignment and fixed scorecard rules; unassigned/wrong-stage/invalid-feedback paths. |
| UC-06 | FR-11, FR-16, NFR-02, NFR-04 | Target application API; invalid filter, denied scope and empty authorized results. |
| UC-07 | FR-16–FR-18 | API exists; unauthorized actor, invalid roles/input, duplicate email, absent user and database failure. |
| UC-08 | FR-15, FR-18 | Target SES sandbox; bounded retry, ambiguous acceptance and unconfirmed delivery; no reversal of the human transition. |

### UC-01 — Create and Publish a Job Requisition

![UC-01 sequence diagram](../design/rendered/UC-01.png)

*Figure 10. [Source](../design/sequence/UC-01.puml). Current writes retain embedded `_audit`; the target standalone audit read API is not implied. [Full-size SVG](../design/rendered/UC-01.svg).*

### UC-02 — Submit an Application and PDF Resume

![UC-02 sequence diagram](../design/rendered/UC-02.png)

*Figure 11. [Source](../design/sequence/UC-02.puml). Verification precedes linking/extraction; repeated completion reuses the existing run. Scheduling and atomic registration are target obligations. [Full-size SVG](../design/rendered/UC-02.svg).*

Candidate own-status access is a separate target subflow already contracted:
`POST /v1/candidate-access-requests` returns a uniform accepted response;
`POST /v1/candidate-access-sessions` exchanges an emailed code for scoped
access; `GET /v1/applications/{id}/candidate-view` returns minimal own-status
data. It must never return profiles, ratings, gaps, stages or AI anomalies.
SDD-D01 defines the code/token lifetimes and five-attempt code limit in §3.3;
remaining request-rate configuration requires later security validation.

### UC-03 — View an AI-Assisted Assessment

![UC-03 sequence diagram](../design/rendered/UC-03.png)

*Figure 12. [Source](../design/sequence/UC-03.puml). A successful authorized read is audited and labelled advisory; it never starts a state transition. [Full-size SVG](../design/rendered/UC-03.svg).*

### UC-04 — Perform a Human-Controlled Pipeline Transition

![UC-04 sequence diagram](../design/rendered/UC-04.png)

*Figure 13. [Source](../design/sequence/UC-04.puml). Accepted atomic state/outbox design; replay and conflict behavior still require contract alignment and implementation. [Full-size SVG](../design/rendered/UC-04.svg).*

SDD-D01 accepts the six-transition matrix previously proposed in the
[workflow report](../reports/oguzhan/WEEK_03_REPORT.md), the target competing-update
`409` response and atomic state/outbox intent. User acceptance is separate from
that earlier report's merge and from independent owner review. The current
OpenAPI still needs the target conflict/replay contract; no endpoint was changed.

### UC-05 — Assign an Interviewer and Submit a Scorecard

![UC-05 sequence diagram](../design/rendered/UC-05.png)

*Figure 14. [Source](../design/sequence/UC-05.puml). Recruiter assignment and fixed rating/version rules are accepted; logical operations avoid inventing unaligned HTTP routes. [Full-size SVG](../design/rendered/UC-05.svg).*

### UC-06 — Filter Applications Within an Authorized Scope

![UC-06 sequence diagram](../design/rendered/UC-06.png)

*Figure 15. [Source](../design/sequence/UC-06.puml). The business job filter maps to contracted `requisition_id`; authorization scope is always added server-side. [Full-size SVG](../design/rendered/UC-06.svg).*

### UC-07 — Administer Users and Role Assignments

![UC-07 sequence diagram](../design/rendered/UC-07.png)

*Figure 16. [Source](../design/sequence/UC-07.puml). Current role changes update the user document and embedded audit together; password hashes are excluded from public responses. [Full-size SVG](../design/rendered/UC-07.svg).*

### UC-08 — Send a Status-Change Notification

![UC-08 sequence diagram](../design/rendered/UC-08.png)

*Figure 17. [Source](../design/sequence/UC-08.puml). Accepted SES sandbox, bounded known-failure retries and manual reconciliation of ambiguous acceptance; delivery remains distinct from provider acceptance. [Full-size SVG](../design/rendered/UC-08.svg).*

## 6. Non-functional Design Decisions and Tools

The table links each NFR to a design choice, its rationale/tradeoff, and tools
used or planned. Configured checks and code inspection are distinguished from
fresh runtime results; no performance target or external acceptance is invented.

| NFR | Decision and rationale / tradeoff | Tools and evidence | Remaining verification |
|---|---|---|---|
| NFR-01 — stack | Retain React/TypeScript/Vite and the existing Python/FastAPI backend. Document module boundaries without introducing a distributed-service architecture. This limits operational complexity while keeping provider seams explicit. | Frontend package manifest, FastAPI entrypoint, source-linked class/component models; PlantUML supports reviewable text models. | Architecture review and live integration acceptance; diagrams do not deploy the system. |
| NFR-02 — validation | Use Pydantic request schemas and server checks rather than trusting browser forms. Validation improves feedback while sensitive authentication/user-creation errors are sanitized. | Existing recruitment models and FastAPI error handler; pytest schema/input-validation checks configured in CI. | Negative validation for target endpoints, actual PDF bytes and scope; tests were not rerun for this documentation task. |
| NFR-03 — authentication | Keep existing bcrypt/JWT and current-role checks. SDD-D01 adds scoped candidate code/token durations, five incorrect code attempts and one-time administrator bootstrap. | Existing bcrypt/PyJWT code and configured authentication tests; candidate/bootstrap policy is target design. | Candidate hash/expiry/attempt enforcement, secure bootstrap command and operational key handling require implementation/tests. |
| NFR-04 — confidentiality / authorization | Keep public-IP HTTPS, private versioned S3, TLS/IP-scoped Atlas and candidate/AI separation. SDD-D01 defines organization reads versus assigned-job transitions and recruiter-only interviewer assignment. | Existing role dependencies, source contracts and target sequences; new role/resource policy is approved design. | Browser-trusted TLS, scoped IAM/Atlas and server-side target policy/negative tests remain unverified. Pydantic alone is not an authorization boundary. |
| NFR-05 — source-control privacy | Synthetic-only data; no raw PDF text/prompts/provider responses in audit. SDD-D01 deletes synthetic application data 30 days after final demo and retains operational logs for 14 days. Masking alone does not remove all personal data. | Existing `.gitignore`, provider guard and masking/audit builders; accepted retention rules are target policy. | Record final-demo date and verify deletion across PDF versions, derived results, audit/notifications; real-data use remains outside approval. |
| NFR-06 — resilient processing | SDD-D01 selects atomic owning-document work/outbox intents, renewable claims with stale-worker rejection, stable run/event IDs and dated assessment versions. Shared-host downtime interrupts work but must preserve application/job state. | Existing PyMuPDF and retry helpers; selected durable-worker/outbox design in §3.3 and sequences. | Concrete persistence/claim wiring and exact-version/recovery tests; a selected design is not a tested crash-safety guarantee. |
| NFR-07 — testability | Use deterministic mocks and synthetic fixtures; map critical behavior to unit/integration/BDD scenarios. Mock success cannot substitute for real API/storage acceptance. | CI configures pytest, automated Behave scenarios, frontend Vitest, lint and build. Requirement tests exist separately from implemented-subset CI selection. | Complete target endpoint coverage and live journeys; no fresh runtime suite or end-to-end acceptance is claimed in this report. |
| NFR-08 — performance / quality | Accepted metadata API target: p95 <= 1 second, 10 concurrent users over 5 minutes; AI timings measured separately. Keep bounded PDF/input processing and documented indexes. | k6 measures the target; SonarCloud inspects quality; existing CI has Ruff/ESLint. | Actual workload/results, query plans and SonarCloud evidence remain pending; the numeric target is not a fresh passing result. |
| NFR-09 — delivery | EC2 self-hosting, Parameter Store SecureString, GitHub OIDC and ECR images are selected. Same-host frontend/backend share a source revision and rollback version. Run during course/rehearsal windows. | Existing CI/historical GCP workflow; accepted EC2/ECR/CloudWatch/SES design is documented, not deployed. | Registry provisioning, IAM/KMS/trust policies, workflow, restart/health/logging, budget estimate and rollback evidence. |

For NFR-06, the stage modules `processing.py` and `runner.py` allow at most two
retries after transient provider failures (2 s and 8 s backoff; three attempts
total), one schema-mismatch retry, and no retry for deterministic PDF failures.
The lease-based `resume_processing.py` worker does not yet apply these stage
retries; integration and recovery validation remain pending. Interrupted attempts
are detected by pure helpers after ten minutes; the running application's startup
does not wire that recovery sweep. Documenting these helpers must not claim
durable recovery is complete.

AI input remains untrusted resume data, never authority to change workflow.
Schema validation checks output structure; masking and schemas do not prove
prompt-injection resistance or fairness. Advisory labelling, visible uncertainty,
human decisions, minimized data and synthetic-only provider restrictions remain
essential boundaries. No raw provider response is used as an audit message.

## 7. Accepted Decisions and Remaining Verification

[The named decision/approval matrix](../decisions.md#sdd-review-01--decision-attribution--14-november-2026)
records responsible people, required domain approvals and scoped evidence.
A domain owner's responsibility does not establish that they approved the report.

AWS-MVP-01 and [SDD-D01](../decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026)
record Efe Emin Uzundemir's target-design approval. Earlier alternatives are preserved as history,
not silently treated as the current report's open choices. This does not claim
independent team approval, implementation acceptance or a working deployment.

| Area | Accepted report decision | Remaining implementation / review evidence |
|---|---|---|
| Deployment | EC2 Stockholm (AWS-REGION-01), same-host frontend/API/worker, public-IP HTTPS, S3, Parameter Store, ECR, CloudWatch 14 days | Exact instance/IP, reverse proxy/ACME setup, IAM/KMS, workflow, measured cost/credit eligibility, cold start and rollback. |
| Roles / workflow | Single-organization manager reads, explicitly assigned-job transitions, recruiter-only interviewer assignment, six transitions and replay/conflict rules | Oğuzhan/Efe/Umut review and later source-contract alignment; server authorization/negative tests. |
| Scorecards | Four fixed criteria, 1–5 plus justification, editable drafts and immutable submitted versions | Wire schema/routes, storage and recruiter-authorized reopening tests. |
| Upload / worker | Version-bound S3 verification, accepted grant durations, atomic work intent, renewable claims and outbox | GCS-to-S3 wire adaptation, exact claim timing, stale-worker fencing and interruption/duplicate tests. |
| Notifications | SES sandbox; verified demo identities; one event per human transition, at most two known-failure retries; ambiguous acceptance held for human reconciliation | Sender/recipient verification, provider access and delivery/failure tests; no unrestricted external-recipient acceptance. |
| Retention / audit | Synthetic data deleted 30 days after final demo; separate canonical audit, operational logs 14 days; scoped candidate-code/token policy | Record final-demo date, implement authorized deletion including S3 versions, verify privacy and hash/expiry/attempt enforcement. |
| AI / versions | Fixed Gemini/embedding IDs; new run per analysis; dated last-successful result and separate newer-run status | Kaan review, account/quota availability, synthetic TR/EN adequacy, real adapter and Atlas vector-index details. |
| Bootstrap / performance | One-time administrator command; metadata API p95 <= 1 second, 10 concurrent users, 5-minute measurement | Secure command/runbook and k6 evidence; no default password or achieved performance claimed. |

Efe coordinates; Oğuzhan reviews workflow/scorecards, Kaan AI/PDF, Emirhan
cloud/security, Barkın UI and Umut test evidence. Their review state is not
inferred from the PM's target-design approval. Existing requirements/OpenAPI still contain
older alternatives and gaps: follow-up implementation work must align them with
the approved report, including target `409` behavior and scorecard/S3 wire
contracts. This documentation task does not change those source contracts.

Remaining items are executable design detail, source alignment, owner review
and empirical acceptance rather than unanswered choices among the accepted
alternatives. Historical Turkish records are preserved, not translated or
retroactively closed. No remediation checkbox or old acceptance status changes.

## 8. Verification and Handoff

[The companion verification record](../design/VERIFICATION.md) preserves dated
checks and records this revision's diagram/link validation. It is separate from
the technical design narrative. Models have editable sources, embedded PNGs and
full-size SVGs; static validation does not establish runtime or TA acceptance.

Design review remains with Yeşim Yiğitbaşı. Final approval, authorization to merge,
PDF layout inspection and Learn submission are separate pending actions.
