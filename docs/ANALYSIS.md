# HireTrack — Analysis and Contract Baseline

**Baseline:** [REQUIREMENTS.md](REQUIREMENTS.md) v1.0.2 (16 October 2026); v1.0
baseline commit `3ca0ed0` (01 October 2026) approved by Efe. This analysis does not
add new product scope; it records the design decisions to be implemented, boundaries,
and open parameters.

**6 November 2026 — AWS-DOC-01:** The current cloud target is AWS; services are an
open decision. The [transition record](architecture/AWS_TRANSITION.md) defines
ownership and acceptance gates. The data models below assume a private object storage
capability; GCS/generation terms in the endpoint table are dependencies of the preserved
OpenAPI draft, not an AWS implementation. Adaptation of the upload contract awaits
Efe/Emirhan and relevant AI/frontend/QA review.

**8 November 2026 — W5 local implementation difference:** The application, grants,
verified resume metadata, and single logical extraction job are kept atomically in the
`applications` document. The separate `resume_metadata`/`ai_processing` collection
design below was not implemented as physical collections in this local delivery.
Terminal attempt records are appended within `resume.attempts`; previous attempt
results are not modified. The worker operates with a time-bounded claim and records an
expired attempt as `PROCESSING_INTERRUPTED`; there is no unapproved timeout default or
automatic startup worker. Raw extracted text is not stored.

Under the single-organization decision, a recruiter/manager can read all applications;
an interviewer reads only through `interviewer_ids` ObjectId membership, and an
administrator reads with an audit record. Assignment write APIs and multi-organization
support are not in this delivery; this read representation awaits Oğuzhan/Umut review.
The current wire contract is in [OpenAPI](../api/openapi.yaml), and local tests and live
gates are in the [W5 report](reports/efe/WEEK_05_REPORT.md). Previous GCS and
collection tables are preserved as a design baseline; they do not represent live AWS acceptance.

## 1. Entities and Relationships

```mermaid
erDiagram
    INTERNAL_USER }o--o{ ROLE : assigned_to
    JOB_REQUISITION ||--o{ APPLICATION : accepts
    CANDIDATE ||--o{ APPLICATION : submits
    APPLICATION ||--o| RESUME_METADATA : contains
    APPLICATION ||--o{ AI_PROCESSING : triggers
    APPLICATION ||--o{ AI_ASSESSMENT : produces
    APPLICATION ||--o{ SCORECARD : evaluated_by
    APPLICATION ||--o{ NOTIFICATION_EVENT : triggers
    INTERNAL_USER ||--o{ AUDIT_RECORD : performs_action
    APPLICATION ||--o{ AUDIT_RECORD : relates_to
    JOB_REQUISITION ||--o{ AUDIT_RECORD : relates_to
```

`AI_PROCESSING` stage attempts and the corresponding `AI_ASSESSMENT` are matched via the
same `application_id` and `run_id`. The profile is embedded inside the assessment;
each attempt does not create a separate assessment or a separate profile record.

| Entity | Minimum data / relationship | Boundary |
|---|---|---|
| Internal user / role | user ID, email, bcrypt password hash, active flag; many-to-many roles | Not a candidate account; password or JWT is never written to audit. |
| Job requisition | title, description, location, employment info, required/preferred qualifications, publication status | Requisition owner / acting human is audited. |
| Candidate / application | candidate's required contact info and target requisition; pipeline state | An application is for one requisition; initial state is `Applied`. |
| Resume metadata | application ID, verified object reference, MIME, actual size, SHA-256, verification/processing status | PDF bytes are not placed in MongoDB; unverified objects are not linked to an application. AWS object version/integrity binding format is open; GCS generation belongs to the current API draft. |
| AI processing / assessment | per-stage attempt/status, versions, timestamps, and anomaly; minimum profile embedded in assessment, criterion results, code-calculated fit/gap, and uncertainty | Output is advisory; it has no decision or transition authority. |
| Scorecard | application, assigned interviewer, ratings, feedback, submission timestamp | Created/read only by assigned interviewer; reviewed by authorized recruiter/manager. |
| Notification event | recipient, triggering transition, delivery status, timestamp | Contains no AI prompt, raw output, or internal rationale. |
| Audit record | actor/service, action, timestamp, related entity reference, input/output reference, anomaly | Immutable event record; reference/summary instead of sensitive raw content. |

## 2. Data Minimization and Storage Boundaries

- PDF resumes are kept only in a private object store; the AWS storage service
  has not yet been selected (S3 is an option). `resume_metadata` in MongoDB carries
  metadata such as the verified object reference, size, MIME type, checksum, and processing
  status; it does not carry PDF content or a base64 copy. This target does not mean the
  current GCS contract is implemented on AWS.
- The application form requests only contact data satisfying FR-03. Unnecessary profile
  data is not collected for job requisition matching.
- For reproducibility, audit records retain version, timestamp, actor/service, reference,
  and anomaly summary, along with only type-based counts of masked items.
  Raw resume text, prompts, access tokens, password hashes, and raw provider
  responses are never written to audit.
- Real candidate data, resumes, identity documents, special-category data such as
  health/disability, race/ethnicity, religion, union membership, or sexual orientation,
  passwords, JWTs, or provider keys are never committed to the repository. Testing/demos
  use only synthetic data.
- Retention periods, deletion/anonymization flows, the AWS region, and access logs
  will be decided in the operations design in a way that preserves NFR-04/NFR-05.
- Per Kaan's W2-D08 decision, the Gemini API free tier is used only on synthetic
  data; real candidate data is never sent to this provider configuration. Transitioning
  to real data depends on separately completing provider and storage security gates.

## 3. Audit and AI Processing Flow

Application-bound upload secret → private object store target and object-bound completion token →
direct upload → verification of actual bytes/MIME/signature/SHA-256 at the completion
endpoint → `resume_metadata` binding → asynchronous text extraction →
structured profile → advisory assessment/gap → authorized internal user
view. If completion is repeated, a second extraction is not started for the same
verified object. An invalid upload is neither bound nor processed.

Each stage attempt is a separate `ai_processing` record (`run_id`, `stage`, `attempt`,
`status`); a terminal attempt is immutable, and a retry opens a new record. The API's
aggregate `processing_status` value is derived from the latest attempt of each primary stage;
an embedding failure does not downgrade the core assessment. AI audit writes only outcome
events (there is no `.started`); an authorized assessment read is an `ai.assessment.viewed`
event. When PDF parsing or AI processing fails, the application is preserved; the result
appears as `failed`/`uncertain` and human evaluation continues.
No AI service identity can initiate an `Offer` or `Rejected` transition.

Per Kaan W2-D06, `PROVIDER_TIMEOUT`, `PROVIDER_ERROR`, and
`EMBEDDING_FAILED` are retried at most twice (three attempts total,
exponential backoff); `SCHEMA_MISMATCH` is retried once. Deterministic PDF-originated
errors and `LANGUAGE_UNSUPPORTED` are not retried. On application
startup, any `processing` attempt older than 10 minutes transitions to
`failed` with `PROCESSING_INTERRUPTED`; an allowed retry is opened in a separate attempt
record. `fit_rating` is not assigned directly by the LLM: the results of known
criteria are calculated in code according to `score_v1` weights; if all criteria are
`unknown`, the score field is omitted.

## 3.1 Atlas Development Indexes

The indexes verified by the user as created on the Atlas development cluster
are listed below. The backend keeps field names and query ordering aligned with
this record; MongoDB's default index on `_id` is not created separately.

| Collection | Index name | Key | Option | Purpose |
|---|---|---|---|---|
| `internal_users` | `uq_internal_users_email` | `email: 1` | `unique: true` | Speeds up login lookup and prevents duplicate emails. |
| `applications` | `ix_applications_job_state` | `job_id: 1, state: 1` | — | Speeds up recruiter lists by job requisition and pipeline state. |
| `audit_records` | `ix_audit_entity_time` | `entity_id: 1, occurred_at: -1` | — | Retrieves an entity's audit history from newest to oldest. |
| `job_requisitions` | `ix_requisitions_status` | `status: 1` | — | Speeds up queries for published job requisitions. |

These indexes are the initial set for functional queries. When new query patterns
emerge, additional index requirements are evaluated using Atlas Performance Advisor
and query measurement; unused indexes are not added.

## 3.2 MongoDB Collection Design (Week 2)

This table binds logical entities to physical storage boundaries. The fields are minimum
design fields; they are not yet implemented collections or migrations.
`Candidate` is not a separate account/collection: contact details are kept only inside
the respective `application`. `Role` is a fixed permission name and is stored inside
`internal_users.roles`. This avoids generating unnecessary candidate copies and role documents.

| Collection | Minimum fields and relationships | Storage / access boundary |
|---|---|---|
| `internal_users` | `_id`, normalized `email`, `display_name`, `password_hash`, `roles[]`, `active`, created/updated timestamps | Internal user only; password hash never appears in API or audit responses. |
| `job_requisitions` | `_id`, title, description, location, employment type, required/preferred qualifications, `status`, timestamps | Public queries return only `published` records. |
| `applications` | `_id`, `job_id`, embedded minimum `candidate` contact info, `state`, timestamps; interviewer assignment reference | `job_id` references the requisition. Candidate contact info is protected at resource scope across all list/read paths. Assignment format is finalized by Oğuzhan's workflow decision. |
| `resume_metadata` | `_id`, `application_id`, verified object reference, actual MIME/size/SHA-256, verification/processing status, timestamps | PDF bytes reside only in the private object store; metadata is not considered accepted prior to actual byte verification. Object key is never exposed to unauthorized users. AWS service/region/access and object version binding format are open; GCS key/generation is the current contract draft. |
| `candidate_access` | `_id`, `application_id`, purpose, token hash, expiration and usage timestamps; for upload completion: object key, expected size/SHA-256, and status | Initial upload secret, object-bound completion token, and verified email read token carry separate purposes/scopes; raw tokens are not stored or written to audit/logs. TTL/renewal settings await Emirhan's review. |
| `ai_processing` | `_id`, `application_id`, `run_id`, `stage`, `attempt`, `status`, model/prompt/schema version, `anomaly_code`, timestamps | Each stage attempt is a separate immutable terminal record; retry opens a new attempt. Raw text, prompts, and provider responses are not persistently stored; failures do not delete the application. |
| `ai_assessments` | `_id`, `application_id`, `run_id`, embedded minimum `CandidateProfile`, criterion results, `fit_rating`, `rating_basis`, gap, uncertainty, `anomaly_code`, versions, timestamp | Efe's 16 October MVP storage decision: the profile is embedded into the same run's assessment document; no separate `candidate_profiles` collection is opened. Read only by authorized internal users; never produces `Offer`/`Rejected`. |
| `scorecards` | `_id`, `application_id`, `interviewer_id`, structured ratings and feedback, submission timestamp | Submitted only by assigned interviewer; reviewed by authorized recruiter/manager. |
| `notification_events` | `_id`, `application_id`, recipient reference, triggering transition, delivery status, timestamp | Candidate-safe content; contains no raw AI output or internal rationale. |
| `audit_records` | `_id`, `entity_type`, `entity_id`, human/service actor reference, `action`, timestamp, input/output reference, `anomaly_code`; on AI service events: `service_name`, model/prompt/schema/embedding versions, and `masked_counts` | Append-only record; candidate contact info, secrets, and raw content are not retained. On human `ai.assessment.viewed` events, the human actor is tracked instead of a service name. |

For `candidate_access`, token hash lookup and expiration cleanup will be evaluated
as indexes only alongside application queries and Emirhan's retention decision;
they are not created indexes.

The `application_id` and `job_id` relationships are enforced by application validation;
MongoDB does not enforce automatic foreign keys on them. Deletion and retention period
depend on the R-02 decision. Index or collection creation is not part of this document change.

## 3.3 Query and Index Rationale

The existing four Atlas indexes remain as listed in Section 3.1. The access patterns
below show how additional index needs will be verified; **recommendations are not
created indexes**.

| Query / need | Current support | Next measurement or decision |
|---|---|---|
| Finding internal user by normalized email | `uq_internal_users_email` | Equality is used on login lookup; `email` normalization must be identical on write and lookup paths. |
| Listing published job requisitions | `ix_requisitions_status` | Once sorting on `/jobs` pagination is finalized, run an `explain` comparison for `(status, _id)`. |
| Filtering recruiter applications by job and state | `ix_applications_job_state` | Measure role/resource filter selectivity and pagination order with actual queries. |
| Reading an entity's audit history starting from latest event | `ix_audit_entity_time` | Verify `entity_type` discrimination and sorting need in the query plan; authorize audit access separately. |
| Finding an application's PDF metadata | No registered index yet beyond `_id` | Once the one-to-one relationship and upload retry policy are finalized, evaluate uniqueness on `resume_metadata.application_id`. |
| Finding stage attempts and retries | No registered index yet beyond `_id` | Verify `(application_id, run_id, stage, attempt)` uniqueness and latest-attempt lookup query before implementation. |
| Finding an application's embedded profile/assessment | No registered index yet beyond `_id` | Measure the `ai_assessments(application_id, created_at)` query with the versioning/G-07 decision and `explain`; do not open a separate profile collection. |
| Similarity search with profile embedding | No Atlas Vector Search index yet | After Kaan's embedding model/dimension is determined, design the vector path, application scope filter, and deletion flow; not claimed as created. |
| Reading an application's assessment, scorecard, or notification history | No registered index yet beyond `_id` | Measure `application_id`-focused queries after Kaan/Oğuzhan's versioning, assignment, and retry decisions. |

Index acceptance evidence: query shape, `explain` output, expected sort order,
uniqueness rationale, and write cost are recorded together. Premature indexes are
not created in Atlas for uncertain queries.

## 4. RBAC Permission Matrix

`Own` means the candidate's own application; `Assigned` means the assigned interviewer's
application; `Relevant` means the hiring manager's relevant/shortlisted application.
Administrator access is limited to operational support and is audited; viewing candidate
data unnecessarily is not an authorized permission.

| Capability | Candidate | Recruiter | Hiring Manager | Interviewer | Administrator |
|---|---:|---:|---:|---:|---:|
| List/view details of published requisitions | Yes | Yes | Yes | Yes | Yes |
| Create application / read own application | Yes / Own with verified email | — | — | — | — |
| Create, edit, publish, close requisition | — | Yes | Review | — | Yes |
| Read application | Own | Yes | Relevant | Assigned | Audited operational |
| Read AI assessment | No | Yes | Relevant | Assigned | Audited operational |
| List applications by requisition/state | — | Yes | Relevant | Assigned | Audited operational |
| Initiate pipeline transition | — | Yes | Relevant applications | — | — |
| Assign interviewer; review scorecard | — | Yes | Yes | Own submission | Yes |
| Submit scorecard | — | — | — | Assigned | — |
| Manage users, roles, and assignments | — | — | — | — | Yes |

### 4.1 API Operations and Resource Scope

This table maps the [OpenAPI draft](../api/openapi.yaml) to operations;
it is not evidence of implemented authorization yet. `R` is recruiter, `M` is hiring
manager, `I` is interviewer, `A` is administrator; `Relevant` and `Assigned` are the
scopes defined above. No internal JWT/role is defined for candidates.

| Operation | Access in current contract | Resource rule / open item |
|---|---|---|
| `GET /health`, `POST /auth/login` | Public | Health response contains no secrets; login issues JWTs only to internal users. |
| `GET /auth/me` | Authenticated internal user | Returns only the JWT holder's user record; password hash is never returned. |
| `GET /jobs`, `GET /jobs/{job_id}` | Public | Published requisitions only; closed/draft requisitions are not exposed externally. |
| `POST /applications` | Public | Application to a published requisition; initial state `Applied`. Response returns a short-lived, application-bound upload secret once; secret is stored only as a hash in the database. |
| `POST /applications/{id}/resume-upload-initiation` | Application-bound upload secret | Application ID alone is insufficient. Declared PDF is at most 5 MB; expected SHA-256 is accepted. Issues an object-bound completion token, but does not bind the PDF or start AI at this stage. |
| `POST /applications/{id}/resume-upload-completion` | Application- and object-bound completion token | Backend verifies actual GCS bytes, MIME/signature, size, and SHA-256; only successful verification binds metadata and starts a single extraction run. Invalid object returns `422`; GCS access failure returns `503`. Duplicate valid calls do not create a second run. |
| `POST /candidate-access-requests`, `POST /candidate-access-sessions` | Public; email proof flow | Response to application ID + email request is generic; a single-use code is sent to email. Once verified, issues a short-lived read token scoped only to that application. Code/token is never written to URLs, logs, or audit. |
| `GET /applications/{id}/candidate-view` | Verified candidate access token | Only own application state and minimum fields; AI profile, assessment, and internal evaluations are never exposed (Kaan W2-D04a). |
| `GET /applications`, `GET /applications/{id}` | R; M `Relevant`; I `Assigned`; A audited operational | Resource scope is enforced before filters; candidates have a separate own-view operation. |
| `GET /applications/{id}/assessment` | R; M `Relevant`; I `Assigned`; A audited operational | Uncertainty/anomaly and advisory label are preserved; a successful read produces `ai.assessment.viewed` with a human actor. Candidate tokens cannot access this endpoint. |
| `GET /applications/{id}/audit-records` | R; M `Relevant`; A | Response contains no raw PDF, prompt, token, or password; A access is audited. |
| `POST /applications/{id}/transitions` | R; M `Relevant` | Authenticated human; invalid state transition returns `422`. Administrator and AI/service accounts are not permitted. Awaits Oğuzhan's resource scope review. |
| `GET/POST /requisitions`, `PATCH /requisitions/{id}`, `POST .../publish`, `POST .../close` | R; A | Write operations are audited. For M, only review rights are documented; there is no separate management endpoint. |
| `GET/POST /users`, `GET /roles`, `PUT /users/{id}/roles` | A | Internal user/role management; write operations are audited. |
| Scorecard and interviewer assignment | R/M review and assignment; I `Assigned` submission | Endpoints and assignment contract for FR-12–FR-14 do not exist yet; awaiting Oğuzhan/Efe design. |

On operations requiring a JWT or candidate access token, missing/invalid credentials
return `401`, missing role or resource authorization returns `403`, and `404` may be
used to hide the existence of a record outside a valid actor's scope. Schema and
business-rule errors return `422`. If an upload secret is missing/invalid, `401` is
returned; if a valid secret is applied to the wrong application, `404` is returned.
An email access request never discloses record existence.
Proof of assignment and `Relevant` scope must be enforced at the resource level;
the JWT role name alone is not sufficient.

## 5. Workflow and Human Decision Control

States: `Applied`, `Screened`, `Technical Interview`, `Offer`, `Rejected`.
A transition request arrives with the JWT of an authenticated human; service account/AI
operations are not accepted. All transitions, and specifically `Offer` and `Rejected`,
may be initiated only by an authorized human in the `recruiter` or `hiring_manager` role;
for a hiring manager, relevant application scope is mandatory.
An administrator cannot initiate transitions;
unauthorized requests return `403`, and rule-violating transitions return `422`. Transitions
are audited with actor, previous/next state, reason (when provided), and timestamp. This rule
is an integral part of the `POST /applications/{application_id}/transitions` contract
in [api/openapi.yaml](../api/openapi.yaml).

## 6. Requirements Traceability

| Requirement | Analysis / contract evidence |
|---|---|
| FR-01–FR-02 | Entity table: Job requisition; `POST/PATCH /requisitions`, `POST /requisitions/{id}/publish` |
| FR-03–FR-05 | Entity table: Application/Resume; `POST /applications`, `POST /applications/{id}/resume-upload-initiation` |
| FR-06–FR-08 | Entity/flow: AI processing/assessment; `GET /applications/{id}/assessment` |
| FR-09–FR-11 | Sections 4–5; `GET /applications`, `POST /applications/{id}/transitions` |
| FR-12–FR-14 | Scorecard entity and RBAC matrix; subsequent contract extension beyond Week 1 API |
| FR-15 | Notification event entity; transition event to be published, detailed endpoint in subsequent contract extension |
| FR-16–FR-17 | Section 4; `/auth/*`, `/users`, `/roles`, `/users/{id}/roles` |
| FR-18 | Audit record and Section 3; `GET /applications/{id}/audit-records` |
| NFR-01–NFR-05 | FastAPI/Pydantic/JWT/bcrypt contract; Section 2; OpenAPI error schemas |
| NFR-06 | Section 3, AI/parse anomaly fields |
| NFR-07–NFR-09 | Week 1 backlog W1-07; test/CI/performance delivery evidence in subsequent packages |

## 7. Open Technical Parameters and Risk Register

| ID | Parameter / risk | Owner | Decision timing | Mitigation / acceptance criterion |
|---|---|---|---|---|
| R-01 | PDF size is decided; actual object byte verification and AWS contract adaptation remain open | Kaan; Efe API and Emirhan security review | Before upload implementation | 5 MB/MIME/signature/SHA-256 and idempotent completion are preserved; on AWS, extraction from the exact verified object and synthetic retry/overwrite/failure tests are required. The 10-page/~30,000-character limit is verified in Kaan's prototype. |
| R-02 | Resume/audit retention period and deletion policy are open | Efe / Emirhan | Deployment design | Retention period is set with data owner/approval requirements; a verifiable deletion flow is written for the selected AWS object store and Mongo. Existing GCP data/resources require an inventory and separate migration/deletion decision. |
| R-03 | Gemini API free tier selected only for synthetic data; gates for transitioning to real data remain open | Kaan; Efe data and Emirhan security review | AI design | Model version and real-data gates are verified separately; real candidate data is never sent to the free tier. Raw prompts/responses are never written to audit. |
| R-04 | Notification provider/delivery policy is open | Oğuzhan / Emirhan | Workflow design | Event outbox, delivery status, and a template that leaks no AI content are accepted. |
| R-05 | Numerical performance targets are open | Umut / Emirhan | Quality gate | k6 thresholds and measurement environment for critical flows are documented. |
| R-06 | AWS service/region, IAM, and signed upload contract are open; GCS draft not yet adapted | Emirhan; Efe API, Kaan/Barkın/Umut review | Before AWS implementation | Private storage, least privilege, short-lived URLs, create-only behavior, TLS, and safe audit; AWS-DOC-01 transition gates are verified. |

In Week 2, the status, impact, evidence, and conflicting decisions for these risks
are tracked in [Efe's work record](reports/efe/WEEK_02_EFE.md). Open parameters
must not be used as approved values.
