# HireTrack — Software Design Report

**Task:** SDD-01 — course software-design announcement, steps 1–5.

**Date:** 10 November 2026. **Version:** 1.1 review draft — AWS-MVP-01 accepted design.

**Coordinator:** Efe Emin Uzundemir, as recorded in the [personnel plan](../PERSONEL_PLAN.md).

**Preparation:** AI-assisted documentation; independent human review and acceptance pending.

**Code baseline:** `65c4a52cde367199fc836bb3ec6e2555bd6946b7`. Local `main` matched the live GitHub `main` SHA before branch creation, checked with `gh api repos/bufubro-1/HireTrack/commits/main --jq .sha`.

**Delivery branch:** `docs/sdd-01-software-design`. No GitHub Issue number has been assigned for SDD-01; this report records the explicitly tracked task.

**Design decision update:** The user accepted AWS-MVP-01 and public-IP AWS
self-hosting in this conversation on 10 November. This approves the target
direction below; independent team review, implementation and live acceptance
remain pending. Runtime/code evidence still uses the unchanged code baseline.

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

The supplied course announcement sets **11 November 2026** for the PR/reviewer
step and **15 November 2026** for PDF submission after approval. This task
prepares steps 1–5 only. PR creation, reviewer assignment, PDF generation and LMS
submission are separate work. A later PDF must contain the diagram images
directly; links to editable sources supplement those images.

## 2. Implementation Baseline and Design Conventions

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

![Component architecture showing current code and target integrations](../design/rendered/COMPONENT_ARCHITECTURE.svg)

*Figure 1. Components and implementation boundaries. [PlantUML source](../design/arch/COMPONENT_ARCHITECTURE.puml).*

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

![Accepted EC2 public-IP demo deployment with retained GCP Atlas](../design/rendered/TARGET_DEPLOYMENT.svg)

*Figure 2. Target deployment, not evidence of live resources. [PlantUML source](../design/arch/TARGET_DEPLOYMENT.puml).*

The user accepted [AWS-MVP-01](../architecture/AWS_TRANSITION.md#aws-mvp-01--accepted-course-demo-design--10-november-2026)
after reporting **USD 160 in AWS credits**, intermittent classroom/demo use,
and an existing Atlas cluster on **GCP Belgium (`europe-west1`)**. The later
clarification explicitly selects access through an **AWS public IP**. The
credit balance, covered services and expiry have not been independently checked.

| Design decision | Selected direction | Rationale / tradeoff |
|---|---|---|
| Compute | One Docker-based EC2 host in Frankfurt, `eu-central-1`; initial 2 vCPU / 4 GiB candidate | Small course deployment with limited setup. Exact instance SKU and capacity need rehearsal/cost validation. One host is a shared failure domain. |
| Frontend | Serve built React/Vite files on that EC2 host at `/`, with API at `/v1` | Matches self-hosting and avoids a separate Amplify or CloudFront deployment. Requires SPA fallback and same-origin API configuration. |
| Access / HTTPS | Public AWS IP, with publicly trusted IP certificate and automatic renewal; no purchased domain required | Supports the chosen demo address. Exact stable-IP allocation, reverse proxy/ACME tooling and intermittent-host renewal must be tested. |
| PDF storage | Private S3 with direct, scoped upload | Keeps PDF bytes outside the host/database. Create-only writes, actual-byte checks and exact-object reads remain required. |
| Worker / recovery | Durable MongoDB job records and a separate worker on the same EC2 host | Avoids a new queue service at demo scale. Atomic registration/claiming, lease/reclaim and idempotency require implementation; an in-memory background task is insufficient. |
| Secrets | Parameter Store `SecureString`, accessed with scoped runtime identity | Fits a small demo secret set. IAM/KMS delivery and rotation details need security review. |
| Database / network | Retain GCP Belgium Atlas; TLS, scoped DB identity and server-IP allowlist | Avoids migration work. Measure cross-cloud latency and verify any plan-dependent transfer charges; cross-cloud VPC peering is not assumed. |
| Release | GitHub Actions with OIDC and version-identifiable container images | Preserve common frontend/backend source revision and known rollback version. Actual registry, trust policy and workflow changes remain pending. |
| Operation / budget | Run for classroom/rehearsal windows using the user-reported USD 160 credit | No continuous availability promise. Estimate retained disk/IP/storage/log/transfer costs and confirm credit eligibility before provisioning. |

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

These choices supersede earlier AWS alternatives for this demo. MongoDB Atlas,
AI/email provider decisions and human hiring authority are preserved. The design
does not select DocumentDB, Bedrock, SES or an additional queue service.

The retained upload contract is explicitly GCS-specific: its signed headers
and object generations cannot be relabelled as AWS behavior. Diagrams use
provider-independent storage responsibilities while preserving this contract
gap. Future AWS OIDC and IAM settings require live verification. An HTTP 200
health response alone is insufficient: deployment acceptance requires
`status=ok` and `database.status=connected` as well as the relevant live checks.

## 4. Static Design

### 4.1 Implemented Recruitment Types

![Actual recruitment request types and Python module operations](../design/rendered/RECRUITMENT_TYPES.svg)

*Figure 3. Pydantic types and module dependencies. [PlantUML source](../design/class/RECRUITMENT_TYPES.puml).*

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

![Actual AI profile, provider, processing and result types](../design/rendered/AI_PROCESSING_TYPES.svg)

*Figure 4. Selected AI/PDF types. [PlantUML source](../design/class/AI_PROCESSING_TYPES.puml).*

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

![Conceptual target domain relationships and storage boundaries](../design/rendered/TARGET_DOMAIN.svg)

*Figure 5. Target domain entities, not implemented Python classes. [PlantUML source](../design/class/TARGET_DOMAIN.puml).*

Applications connect jobs, verified resumes, processing attempts and advisory
results. Interview assignments control access to scorecards. Notifications
refer to human transitions; audit records identify human/service actors,
related entities, safe references and versions. Resume references show possible
history, not an approved multiple-active-resume policy. Assignment persistence,
resume lifecycle, and dedicated audit integration remain owner decisions.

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
| UC-04 | FR-09–FR-11, FR-15, FR-18 | Target; forbidden actor/resource/state pair, concurrent updates and audit/event consistency. |
| UC-05 | FR-12–FR-14, FR-16, FR-18 | Target; unassigned interviewer, wrong stage, invalid feedback and open permissions/schema. |
| UC-06 | FR-11, FR-16, NFR-02, NFR-04 | Target application API; invalid filter, denied scope and empty authorized results. |
| UC-07 | FR-16–FR-18 | API exists; unauthorized actor, invalid roles/input, duplicate email, absent user and database failure. |
| UC-08 | FR-15, FR-18 | Target; provider failure/timeout and unconfirmed delivery; no reversal of the human transition. |

### UC-01 — Create and Publish a Job Requisition

![UC-01 sequence diagram](../design/rendered/UC-01.svg)

*Figure 6. [Source](../design/sequence/UC-01.puml). Current writes retain embedded `_audit`; the target standalone audit read API is not implied.*

### UC-02 — Submit an Application and PDF Resume

![UC-02 sequence diagram](../design/rendered/UC-02.svg)

*Figure 7. [Source](../design/sequence/UC-02.puml). Verification precedes linking/extraction; repeated completion reuses the existing run. Scheduling and atomic registration are target obligations.*

Candidate own-status access is a separate target subflow already contracted:
`POST /v1/candidate-access-requests` returns a uniform accepted response;
`POST /v1/candidate-access-sessions` exchanges an emailed code for scoped
access; `GET /v1/applications/{id}/candidate-view` returns minimal own-status
data. It must never return profiles, ratings, gaps, stages or AI anomalies.
This report adds no token lifetime or abuse-limit default.

### UC-03 — View an AI-Assisted Assessment

![UC-03 sequence diagram](../design/rendered/UC-03.svg)

*Figure 8. [Source](../design/sequence/UC-03.puml). A successful authorized read is audited and labelled advisory; it never starts a state transition.*

### UC-04 — Perform a Human-Controlled Pipeline Transition

![UC-04 sequence diagram](../design/rendered/UC-04.svg)

*Figure 9. [Source](../design/sequence/UC-04.puml). The consistency boundary expresses required behavior, not an approved transaction/outbox implementation.*

The five states are `Applied`, `Screened`, `Technical Interview`, `Offer`,
and `Rejected`. Oğuzhan's proposed six-forward-transition/19-denial matrix
is recorded in the [workflow report](../reports/oguzhan/WEEK_03_REPORT.md).
Its merge does not establish shared product/API/QA acceptance. The diagram
therefore calls an allowed-state-pair check without inventing a finalized
matrix, race-response code, outbox or idempotency-key contract.

### UC-05 — Assign an Interviewer and Submit a Scorecard

![UC-05 sequence diagram](../design/rendered/UC-05.svg)

*Figure 10. [Source](../design/sequence/UC-05.puml). Logical operations are used because assignment/scorecard HTTP endpoints and final rating schemas are not contracted.*

### UC-06 — Filter Applications Within an Authorized Scope

![UC-06 sequence diagram](../design/rendered/UC-06.svg)

*Figure 11. [Source](../design/sequence/UC-06.puml). The business job filter maps to contracted `requisition_id`; authorization scope is always added server-side.*

### UC-07 — Administer Users and Role Assignments

![UC-07 sequence diagram](../design/rendered/UC-07.svg)

*Figure 12. [Source](../design/sequence/UC-07.puml). Current role changes update the user document and embedded audit together; password hashes are excluded from public responses.*

### UC-08 — Send a Status-Change Notification

![UC-08 sequence diagram](../design/rendered/UC-08.svg)

*Figure 13. [Source](../design/sequence/UC-08.puml). Provider acceptance and confirmed delivery are distinct. Retry and deduplication remain open design decisions.*

## 6. Non-functional Design Decisions and Tools

The table links each NFR to a design choice, its rationale/tradeoff, and tools
used or planned. Configured checks and code inspection are distinguished from
fresh runtime results; no performance target or external acceptance is invented.

| NFR | Decision and rationale / tradeoff | Tools and evidence | Remaining verification |
|---|---|---|---|
| NFR-01 — stack | Retain React/TypeScript/Vite and the existing Python/FastAPI backend. Document module boundaries without introducing a distributed-service architecture. This limits operational complexity while keeping provider seams explicit. | Frontend package manifest, FastAPI entrypoint, source-linked class/component models; PlantUML supports reviewable text models. | Architecture review and live integration acceptance; diagrams do not deploy the system. |
| NFR-02 — validation | Use Pydantic request schemas and server checks rather than trusting browser forms. Validation improves feedback while sensitive authentication/user-creation errors are sanitized. | Existing recruitment models and FastAPI error handler; pytest schema/input-validation checks configured in CI. | Negative validation for target endpoints, actual PDF bytes and scope; tests were not rerun for this documentation task. |
| NFR-03 — authentication | Store bcrypt password hashes; validate signed JWT claims and re-read active users/current roles. Current 15-minute tokens constrain lifetime, at the cost of requiring renewal/login. No raw secret is audit data. | Existing bcrypt/PyJWT code; authentication tests configured in CI; frontend session is in memory. | First-admin provisioning, operational key management and target scoped candidate grants remain separate gates. |
| NFR-04 — confidentiality / authorization | AWS-MVP-01 selects one public-IP HTTPS origin for frontend/API, private S3 and TLS to GCP Atlas with a server-IP allowlist. Keep server RBAC, application scope and candidate/AI separation. Direct upload requires exact-object identity and grant validation. | Existing role dependencies, OpenAPI security schemes and target upload sequence; IP-certificate/renewal and S3 CORS configuration require live review. | Browser-trusted public-IP TLS, scoped IAM/Atlas access and cross-application denial; manager scope remains pending. Pydantic alone is not an authorization boundary. |
| NFR-05 — source-control privacy | Use synthetic examples, no real resumes or secrets; keep raw PDF text/prompts/provider responses out of durable audit. Rule-based masking reduces exposure but does not guarantee removal of all personal data. | `.gitignore`, provider real-data guard, masking and safe audit builders; repository/diff inspection. | Retention/deletion policy, provider approval for real data and operational secret-scanning evidence; no scanner result is claimed here. |
| NFR-06 — resilient processing | AWS-MVP-01 selects MongoDB-backed durable jobs and a separate worker on the same EC2 host. Persist work before dispatch and preserve applications on failure. A shared host can interrupt both processes; durable state, safe claims and reclaim rules are required. | Existing PyMuPDF, schema/retry/attempt helpers and configured pytest suite; durable worker integration remains target code. | Atomic completion/job registration, claim/lease/reclaim, exact-object reads and interruption/idempotency tests. Selecting a worker does not implement these guarantees. |
| NFR-07 — testability | Use deterministic mocks and synthetic fixtures; map critical behavior to unit/integration/BDD scenarios. Mock success cannot substitute for real API/storage acceptance. | CI configures pytest, automated Behave scenarios, frontend Vitest, lint and build. Requirement tests exist separately from implemented-subset CI selection. | Complete target endpoint coverage and live journeys; no fresh runtime suite or end-to-end acceptance is claimed in this report. |
| NFR-08 — performance / quality | Use bounded input/PDF processing and documented query indexes; measure API behavior and inspect code quality before MVP demonstration. These reduce risk without proving numeric service levels. | k6 and SonarCloud are required/planned tools; existing CI includes Ruff and frontend ESLint. Analysis records index intentions/evidence. | k6 workloads, approved numeric targets, SonarCloud results and measured query plans remain unverified here. |
| NFR-09 — delivery | AWS-MVP-01 selects EC2 self-hosting, Parameter Store SecureString, GitHub OIDC and version-identifiable images. Same-host frontend/backend use a common source revision; retain a known rollback version. Run during course/rehearsal windows instead of promising continuous availability. | Existing CI and historical GCP workflow; accepted AWS design is documented, not deployed. | Image registry, IAM/KMS/trust policies, actual workflow, startup after stop, connected health, sanitized logs, budget estimate and rollback evidence. |

For NFR-06, existing code allows at most two retries after transient failures
(three attempts total), one schema-mismatch retry, and no retry for deterministic
PDF failures. Interrupted attempts are detected by pure helpers after ten
minutes; the running application's startup does not wire that recovery sweep.
Documenting these helpers must not claim durable recovery is complete.

AI input remains untrusted resume data, never authority to change workflow.
Schema validation checks output structure; masking and schemas do not prove
prompt-injection resistance or fairness. Advisory labelling, visible uncertainty,
human decisions, minimized data and synthetic-only provider restrictions remain
essential boundaries. No raw provider response is used as an audit message.

## 7. Open Decisions, Conflicts and Acceptance Gates

| Decision / gap | Accountable owners and required review | Treatment in this design |
|---|---|---|
| AWS-MVP-01 implementation and remaining detail | User approved the target direction; Efe coordinates; Emirhan cloud/security/cost; Barkın/Kaan/Umut relevant review | EC2 Frankfurt, same-host frontend/worker, public-IP HTTPS, S3, Parameter Store and retained GCP Atlas are selected in §3.2. Exact instance/IP/certificate tooling, registry, IAM, operational limits and measured acceptance remain pending. GCS wire adaptation is still required. |
| Manager read scope versus transition scope — W2-D01/W2-R08 | Efe + Oğuzhan; Umut scope/denial tests | Requirements retain relevant/shortlisted language; the decision queue records single-organization read direction. Broader reads do not grant transition permission; technical scope/review remain open. |
| Transition matrix, consistency and concurrency | Efe + Oğuzhan; Emirhan persistence; Umut QA | Proposed workflow matrix is referenced as a proposal. No transaction/outbox, retry key or new race error is selected. |
| Interviewer assignment and scorecards — W2-O02 | Efe + Oğuzhan; Barkın UI/Umut QA | UC-05 names recruiter assignment; the requirements role matrix/analysis allow broader actors. Diagram follows UC-05 provisionally and names the conflict; criteria, editing and HTTP contract remain open. |
| Notification eligibility, provider, retry and dedup — R-04 | Oğuzhan + Emirhan; Efe API/Umut QA | Candidate-safe events and no rollback are required. Provider acceptance is not delivery; no exact retry schedule, every-transition trigger or exactly-once guarantee is asserted. |
| Retention/deletion and upload grant limits — R-02/W2-D02/D03 | Efe + Emirhan; Kaan data/AI; Umut tests | No storage duration, upload-secret lifetime or abuse-limit default invented. Rejected-upload cleanup follows the retained contract; operational failure handling still needs acceptance. |
| Embedded audit versus dedicated audit collection/API | Efe backend/data; Kaan AI; Emirhan security/Umut QA | Current user/requisition `_audit` is documented; target standalone audit records and APIs are not claimed implemented. |
| First administrator and index provisioning — W4-01 | Efe + Emirhan; Umut tests | Current user creation ensures the unique email index. Deployment bootstrap, duplicate-data handling and index privileges remain open. |

The [decision queue](../decisions.md) records the user's AWS-MVP-01 acceptance;
it does not imply independent owner review or acceptance of implementation.
Existing Turkish historical documents are linked rather than translated or rewritten.
An unresolved implementation decision does not prevent presenting its required
behavior and current limits for design review.

## 8. Verification and Handoff

### 8.1 Documentation Verification

Initial SDD-01 checks on 10 November 2026, before the AWS-MVP-01 revision:

| Command / inspection | Actual result and limit |
|---|---|
| `PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh` | PASS: all 13 sources passed PlantUML syntax validation and produced SVGs locally. |
| `python3 docs/design/check_design.py` | PASS: 13 named sources, 13 valid SVGs, all 13 images embedded once, task-local links, balanced fences, 8 use-case traceability rows and 9 NFR decision rows. This does not validate runtime behavior or every UML semantic. |
| `bash -n docs/design/render_diagrams.sh` | PASS: shell syntax. A separate invocation without `PLANTUML_JAR` returned exit 1 with the expected actionable diagnostic. |
| OpenAPI completion-response comparison | PASS after correction: both UC-02 `202` response labels expose contracted `application_id` and `processing_status`; run lookup stays internal. Verified against the parsed `ResumeUploadCompletionResult` schema. |
| Visual inspection | Inspected all 13 SVG-derived previews using `rsvg-convert` and white-background contact sheets; checked participant labels, branches, relationships and diagram boundaries. Architecture/class layout was adjusted for readability. PDF page layout has not been tested. |
| Agent review | One read-only reviewer inspected models/report against code and contracts. It found one upload-response mismatch, corrected as described above. It did not verify runtime behavior, live settings or human acceptance; no second agent review is claimed. |

Tool provenance: PlantUML **1.2025.10**, downloaded from the official release
linked in the [rendering guide](../design/README.md), SHA-256
`4a01ea09b317180fb8e7eef712dfdca725409d2ee1919e4b5adfe9d8362b6fe5`.
The JAR and PNG inspection previews are temporary files outside the repository.
The version diagnostic reports missing Graphviz with exit 16; the script accepts
only that known diagnostic, then requires successful syntax/rendering checks.
Architecture/class sources explicitly use Smetana and need no Graphviz install.

Final staged-diff/whitespace and scope checks accompany the delivery commit.
Runtime suites, k6, SonarCloud and deployment checks were not run for this
documentation-only change. Historical CI reports are not fresh test results.

### 8.2 AWS-MVP-01 Revision Verification — 10 November 2026

- `PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh`: PASS, all 13 sources validated and rendered; the two architecture images and UC-02 image changed.
- `python3 docs/design/check_design.py`: PASS, source/image/report matches, task links and heading anchors, 8/8 use-case rows, 9/9 NFR rows, and selected AWS-MVP-01 values across the report and decision records.
- `git diff --check`: PASS for this documentation revision. Existing decision-queue entries after the new dated record are preserved.
- The changed architecture and UC-02 previews were visually inspected. One read-only agent review of this revision found an obsolete index anchor; it was reproduced with the expanded checker, repaired to the current deployment model, and the checker passed. Legacy transition heading IDs are retained for historical links. There was no second review of this revision after that repair.
- No application, OpenAPI, deployment workflow, cloud resource, credit-balance or live TLS check was performed. User-approved direction is distinguished from pending implementation, team review and operational acceptance.

### 8.3 Acceptance and Deferred Delivery

The package is ready for human acceptance only after the recorded documentation
checks and independent review. The coordinator owns the final acceptance record;
relevant backend, frontend, AI, workflow, DevOps/security and QA owners review
their design boundaries. Agent review supplements, and never replaces, human
review. There is no assumed approval from a named teammate or the course TA.

Review evidence belongs with **SDD-01**, its eventual Issue/PR and the relevant
owners' current weekly reports when updates are authorized. This task leaves
application behavior, API schemas, dependencies, CI, cloud resources, historical
reports and remediation acceptance checkboxes unchanged. Security impact is
documentation only: diagrams use no credentials or real candidate records.

Remaining delivery actions are to open the PR and request Yeşim's review by
11 November, resolve comments, obtain approval, then generate a PDF containing
the images and submit it over learn.bilgi by 15 November. Those external actions
and PDF export have not been performed as part of steps 1–5.
