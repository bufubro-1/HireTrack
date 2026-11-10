# HireTrack — AWS transition

**Tracking:** AWS-DOC-01 · **Date:** 6 November 2026<br/>
**Coordination:** Efe Emin Uzundemir · **Cloud/security:** Emirhan Sandal<br/>
**Current status — 10 November 2026:** AWS-MVP-01 records user-approved
course-demo service choices below. AWS resources, credits and deployment remain
**UNVERIFIED**. Documentation change only; the dated 6 November records are
preserved as history.

**Subsequent SDD-D01 acceptance — 10 November:** The user also approved ECR,
CloudWatch Logs (14 days), SES sandbox for verified demo email identities,
version-bound S3 upload, scoped grant durations and MongoDB outbox/worker
behavior. See the [current behavior/data decision](../decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026)
and [report](../CMPE331/SOFTWARE_DESIGN_REPORT.md). These choices supersede the
corresponding open details in the AWS-MVP-01 snapshot below. Nothing is deployed.

## AWS-MVP-01 — Accepted course-demo design — 10 November 2026

The user accepted the revised recommendations after reporting USD 160 in AWS
credits, classroom/demo-only use and an existing MongoDB Atlas cluster on
GCP Belgium (`europe-west1`). The user subsequently confirmed AWS public-IP
self-hosting. [Decision source and ownership](../decisions.md#aws-mvp-01--accepted-course-demo-deployment-design--10-november-2026)
are recorded separately from implementation or team review.

| Capability | User-approved design | Rationale / remaining acceptance |
|---|---|---|
| API compute | One EC2 host, Dockerized FastAPI; Frankfurt `eu-central-1` | Limit setup for intermittent course use. Start with a 2 vCPU / 4 GiB candidate; exact SKU, rehearsal capacity, cost and availability need confirmation. No high-availability or continuous-service promise. |
| Frontend | Built React/Vite files on the same host, `/`; API under `/v1` | Self-hosted same-origin delivery replaces Amplify/S3+CloudFront options for this demo. Verify SPA deep links and actual frontend API-base configuration. |
| Public access | AWS public IP with publicly trusted HTTPS; no purchased domain required | Stable address is needed for access, certificate and Atlas allowlisting. Exact allocation and reverse proxy/ACME tooling remain to be configured and tested. |
| PDF storage | Private Amazon S3 bucket | Preserve direct upload, create-only semantics, byte verification and exact-object identity. S3 selection does not complete the GCS contract adaptation. |
| Runtime secrets | Systems Manager Parameter Store `SecureString` | Small demo secret set; use scoped runtime identity. Key/IAM access, secure runtime delivery and rotation procedure require review. |
| Background work | Durable MongoDB job records; a separate worker process/container on the same EC2 host | Avoid adding a queue service for this scale. Atomic job registration/claiming, lease/reclaim behavior and idempotency still require implementation and interruption tests. |
| Database | Keep Atlas on GCP Belgium `europe-west1`; TLS, scoped DB user and server-IP allowlist | No cluster migration. AWS-to-GCP latency and any tier-dependent transfer costs need verification; ordinary cross-cloud VPC peering is not assumed. |
| Release | GitHub Actions, OIDC and version-identifiable container images | Separate deployment/runtime permissions, same source revision for frontend/backend and a known rollback version. Image registry and actual workflow adaptation remain pending. |
| Operation / funds | Open the host for rehearsals/classes; user reports USD 160 AWS credit | Credit balance, expiry and covered services are not independently verified. Estimate compute, storage, IP, transfer and logging charges; stopping EC2 does not remove retained-resource charges. |

Accepted design does not mean implemented or accepted in staging. Account/IAM
access, exact instance/IP, certificate renewal, cost alarms, image registry,
operational log service/retention, data deletion dates and grant lifetimes remain
owner details. The earlier 10-minute URL / 14-day log suggestions are not adopted
as policy by this record. Existing AI/email provider decisions, privacy and
human-controlled hiring boundaries remain unchanged.

Public-IP certificates are available from Let's Encrypt, but require a compatible
ACME client and automated short-lived renewal. A reverse proxy's default local
CA/self-signed IP certificate is not equivalent to browser-trusted HTTPS.
[IP certificate availability](https://letsencrypt.org/2026/01/15/6day-and-ip-general-availability),
[Caddy IP/local certificate defaults](https://caddyserver.com/docs/automatic-https).
Verify cold-start reachability and certificate renewal for an intermittently
running host before a demo; no live certificate is claimed.

The [current deployment model](../design/arch/TARGET_DEPLOYMENT.puml) and
[Software Design Report](../CMPE331/SOFTWARE_DESIGN_REPORT.md) reflect this
decision. The approved implementation direction is separate from permission to
create resources, deploy, migrate data or change application/API/CI behavior.

## Historical schedule update — 6 November 2026

**AWS-PLAN-02 scheduling update (6 November):** The user targets completing AWS
setup **today, 6 November**, and reports implementation underway. AWS-01 covers
setup and staging of the currently deployable API/frontend; AWS-02 covers
upload/runtime integration through **13 November**, followed by AWS-03 live
quality checks (16–20 November), AWS-04 demo/rollback/freeze (23–27 November)
and AWS-05 release evidence (30 November). The [project plan](../PROJECT_PLAN.md)
defines owners, dependencies and acceptance. These are targets, not completed
work. Service choices must be recorded by Efe/Emirhan before today's setup;
this documentation task does not execute cloud or application changes.

<a id="decision-and-sources"></a>

## Historical provider decision and sources — 6 November 2026

The original AWS-DOC-01 request covered the urgent move from GCP to AWS and confirmed that service
selection should remain open. Management and technical documents are included;
application code and CI changes are separate work. This conversation is the
decision source; no direct conversation permalink is available. It is not a
record of independent team review or approval of a particular AWS architecture.

This direction supersedes the GCP provider baseline, including the 18 October
Cloud Run hosting decision and W2-D03's GCS choice, for future deployment
planning. Historical reports and their recorded evidence remain historical.
The [charter](../CMPE331/CHARTER.md) bounds scope;
[FR-04/05/16/18 and NFR-04/05/06/09](../REQUIREMENTS.md) define upload,
authorization, privacy, recovery and deployment requirements.

Related delivery work: **W4-06 / [Issue #26](https://github.com/bufubro-1/HireTrack/issues/26)**,
DEP-01, R-01/R-02/R-06 and W2-D02/D03. This record does not close them or change
their acceptance status. No new GitHub Issue or Project update is claimed.

<a id="target-capabilities-and-unresolved-service-choices"></a>

## Historical service options — 6 November 2026

The table below preserves the 6 November options; AWS-MVP-01 above supersedes
hosting, region, storage, secrets, worker and access choices. At that earlier
date every service below was an **option, not an accepted selection**. Efe coordinates the decision;
Emirhan prepares feasibility, security, operating effort and cost evidence.

| Capability | GCP baseline / retained dependency | AWS options to evaluate | Decision evidence needed |
|---|---|---|---|
| FastAPI hosting | Cloud Run; current manual staging workflow | EC2 or ECS with Fargate | Runtime/network design, maintenance owner, interruption recovery, cost |
| React/Vite hosting | Firebase Hosting | Amplify Hosting or private S3 origin with CloudFront | HTTPS, SPA route fallback, build configuration, API origin and CORS |
| Private resume storage | GCS; upload draft uses GCS headers/generations | S3 | Private access, conditional upload, verified-object identity, retention/deletion |
| Secrets | GCP Secret Manager references | Secrets Manager or Systems Manager Parameter Store | Scoped access, encryption, version/rotation and runtime delivery design |
| Container images | Artifact Registry | ECR if the chosen deployment uses images | Image digest/SHA traceability and scoped push/pull permissions |
| Operational logs | Cloud Logging | CloudWatch Logs | Sanitized fields, access, retention and cost limits |
| CI deployment identity | GCP Workload Identity Federation | GitHub OIDC with AWS IAM/STS | Repo/environment trust constraints, temporary credentials, separate runtime role |
| Database | MongoDB Atlas | Retain MongoDB Atlas | AWS-to-Atlas TLS/network access and region feasibility; no assumed cluster move |

Database provider, application framework, AI/embedding provider decisions and
email provider choices are unchanged. Moving hosting to AWS does not select
Bedrock, DocumentDB, SES or a new queue, nor authorize an Atlas migration.

<a id="capability-diagram--target-only"></a>

### Historical capability diagram — 6 November, target only

```plantuml
@startuml AWS_TRANSITION
left to right direction
skinparam componentStyle rectangle
actor "Candidate / Staff" as User
cloud "AWS target - service choices OPEN" {
  component "Static frontend hosting\nReact / Vite" as Web
  component "API hosting\nFastAPI /v1 + server RBAC" as API
  storage "Private resume object storage" as Objects
  component "Secrets capability" as Secrets
  component "Sanitized operational logs" as Logs
}
database "MongoDB Atlas\nMetadata, processing state, audit" as DB
component "Existing AI / email providers" as Providers
component "GitHub Actions\nAWS OIDC deployment - planned" as CI
User --> Web : HTTPS
Web --> API : HTTPS /v1
Web --> Objects : scoped upload - contract pending
API --> Objects : authorize / verify / read
API --> DB : TLS / scoped DB user
API --> Secrets : runtime identity
API --> Logs : safe codes / references
API --> Providers : minimized payload
CI ..> API : future reviewed manual deployment
CI ..> Web : same source commit
note bottom of API
  No AWS resources or working upload are asserted.
  Only authorized humans initiate Offer / Rejected.
  Processing recovery remains a design gate.
end note
@enduml
```

## Contract and implementation boundary

**10 November clarification:** AWS-MVP-01 selects S3 and the MongoDB-backed
worker, but does not approve replacement wire schemas or complete integration.
The earlier conditional-write discussion below remains a mechanism to review,
not a silently implemented API contract.

The [OpenAPI draft](../../api/openapi.yaml) still specifies signed GCS PUT,
`x-goog-if-generation-match: 0`, and verification of an exact GCS object
generation. It is **not an AWS-ready upload contract**. Endpoint paths,
request/response schemas, headers, security schemes and status codes are not
changed by AWS-DOC-01. No upload implementation or client compatibility is
claimed. Current data/DFD models describe provider-independent capabilities;
their labels do not replace the wire contract.

AWS-PLAN-02 now schedules that adaptation and implementation as AWS-02
(6–13 November). Existing GCP contract details remain the recorded draft until
the implementers update and review the API/client contract with actual tests;
today's AWS-01 environment acceptance does not require claiming those future
features already work. Local/synthetic API/UI/AI development and CI continue
in parallel.

Efe owns the subsequent contract adaptation, with Emirhan's security, Kaan's
PDF/AI and Umut's test review. It must preserve application-scoped authorization,
create-only upload, verified byte identity through extraction, 5,000,000-byte
limit, actual MIME/PDF signature/SHA-256 checks and idempotent completion.
Rejected or unavailable uploads must not start extraction; processing failures
preserve the application. Secret expiry, retry/abuse limits and retention remain
owner decisions, not invented defaults.

If S3 is selected, a presigned URL alone does not provide create-only or
single-use semantics. AWS documents that a URL may be reused while valid and
can replace an existing object. Keep signed URLs out of logs and persisted
client state. [S3 presigned URL behavior](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)

Evaluate signed conditional writes such as `If-None-Match: *` together with
bucket policy, CORS and error handling. This is a candidate mechanism, not a
replacement schema approved here. Define how completion and extraction read
the same verified object despite subsequent writes/deletes; do not equate GCS
generation, S3 VersionId, ETag and SHA-256. [S3 conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)

The current [staging workflow](../../.github/workflows/deploy-staging.yml)
remains **manual and GCP-specific**. It is not converted, invoked or validated
by this change. Legacy cloud architecture, OIDC and CI plans remain historical
guides; GCP resource names, IAM roles and billing evidence cannot be reused as
AWS configuration or proof.

<a id="decision-owners-risks-and-delivery-gates"></a>

## Historical decision gates and schedule — 6 November 2026

The table preserves the earlier targets and ownership. AWS-MVP-01 now records
the selected demo direction; account/service setup, operational policy and live
acceptance still require the listed owners' evidence. Past target dates are not
new completion claims or automatically rescheduled commitments.

| Open decision / risk | Owner and review | Required evidence before AWS acceptance |
|---|---|---|
| Account/admin access, region and service availability | Emirhan; Efe coordinates | AWS-01, 6 November: authorized access confirmation and region selection; no account secrets in reports |
| Budget and cost exposure | Efe + Emirhan | AWS-01, before today's setup: expected compute, storage, network and logging costs; agreed budget/alerts. GCP credits and the historical ₺500 alert do not establish an AWS budget |
| API/frontend/secrets/logging/image services | Emirhan proposes; Efe coordinates, Barkın reviews frontend | AWS-01, 6 November: recorded choices and rationale, deployment/rollback plan and ownership |
| Atlas connectivity / DEP-01 | Efe + Emirhan | AWS-01, 6 November: scoped DB identity, selected network path, runtime secret injection and connected health; no default global allowlist |
| Upload adaptation / R-01, R-06, W2-D02/D03 | Efe + Emirhan; Kaan/Barkın/Umut review | AWS-02, 13 November staging checkpoint: reviewed API/client contract, least-privilege private storage and synthetic/live success/failure tests |
| Retention, deletion and migration need / R-02 | Efe + Emirhan; Kaan reviews AI data | Inventory during AWS-01; policy before AWS-02 live upload acceptance. Any required transfer or deletion needs separate authorization and verification |
| Interrupted PDF/AI work | Efe + Kaan; Emirhan/Umut review | AWS-02 implementation and AWS-03 live failure checks: persistent state and tested recovery/idempotency; changing host or using BackgroundTasks alone is insufficient |
| Cutover and old GCP resources | Efe + Emirhan | Verified AWS acceptance, explicit traffic/rollback decision, preserved evidence and separate approval for shutdown/deletion |
| Schedule impact | Efe; actual effort/blockers from owners | AWS-01 target today and AWS-02 staging checkpoint 13 November are now scheduled in PERT/Gantt. If either slips, record the effect on design/live tests that day; actual effort and capacity remain unverified |

For future AWS CI, require short-lived OIDC credentials, least-privilege deploy
and runtime identities, no cloud access for PR jobs, and an explicitly reviewed
manual deployment. Constrain audience and subject to the intended repository
and environment. For an environment-based subject such as
`repo:bufubro-1/HireTrack:environment:staging`, use environment deployment branch
rules to restrict `main`; do not assume that subject also contains the branch.
Live trust policies and environment rules remain **UNVERIFIED**.
[AWS OIDC trust guidance](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html),
[GitHub AWS OIDC and environments](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)

Future acceptance requires the same source commit across API/frontend,
image/deployment revision evidence as applicable, HTTPS and SPA deep-link
checks, and `/v1/health` with `status=ok` and `database.status=connected`;
HTTP 200 alone is insufficient. Umut verifies 401/403 and cross-application
denial, expired/tampered upload grants, overwrite attempts, invalid/oversized
PDFs, checksum mismatch, storage failure and repeated completion using only
synthetic data. Kaan/Efe verify interrupted processing recovery without a
duplicate run or lost application. Emirhan verifies secret isolation,
sanitized logs and rollback. No such live checks have been run for this task.

Course deadlines stay **15 November (design), 22 November (test report),
30 November (codebase)**. The [PERT](../CMPE331/pert_chart.plantuml) and
[Gantt](../CMPE331/gantt_chart.plantuml) remain the schedule baseline; AWS
direction alone does not prove those dates achievable.

Review and acceptance evidence belongs in the [decision queue](../decisions.md),
the related Issue/Project when separately authorized, and each owner's current
weekly report. Historical reports, remediation checkboxes and inaccessible
cloud/GitHub settings are not retroactively accepted by this document.

## Documentation verification — 6 November 2026

At initial documentation verification, local `main`/HEAD was `cdf1b26` and the
cached `origin/main` matched. Those checks used uncommitted working-tree edits;
no fetch, live GitHub/cloud inspection, commit, push, PR or deployment had been
performed. The results below record that initial snapshot, not live AWS acceptance.

**PR preparation (6 November):** The user subsequently authorized publishing
these changes as a PR. A read-only GitHub API check confirmed that live `main`
still points to `cdf1b266395707e4852d0b442f1e368fb42a03ba`. The delivery branch is
`docs/aws-doc-01-transition`; commit, review and CI evidence belongs to its PR.
AWS service choices await Efe/Emirhan's decisions; cloud settings remain
unverified and setup is separate work.

| Fresh check | Result and limit |
|---|---|
| `python3 /tmp/hiretrack-check-aws-docs.py` (temporary local checker) | PASS: task Markdown link targets/fences, intended model-label changes, ten E-R collections, additive historical notes, unchanged protected files and identical parsed OpenAPI. One pre-existing missing link remains in `docs/decisions.md`: `reports/efe/PHASE_0_BASELINE_2026-10-28.md` |
| `git diff --check -- docs frontend/README.md api/openapi.yaml` | PASS for task changes. The new transition document was separately checked for trailing whitespace |
| `git diff --check` | FAIL only on four pre-existing trailing-whitespace lines in the user's already-modified remediation TO-DO; its task-start content hash is unchanged |
| From `backend`: `.venv/bin/python -m pytest tests/test_schema_validation.py -q` | 8 passed, 1 Starlette deprecation warning, Python 3.14.9. Schema-fixture checks only; no upload, AWS, Atlas or end-to-end acceptance |
| PlantUML/model inspection | Start/end and existing diagram structure checks passed; a local PlantUML renderer was unavailable. Full syntax/rendering and visual layout remain unverified; SVG/PDF exports unchanged |

Application code, CI, API schemas, PERT/Gantt dates, human decision authority
and the user's remediation edits are preserved. No credentials or candidate
records were needed. Efe/Emirhan and the relevant frontend/AI/QA owners still
review the documented proposals before service-specific implementation.

Suggested PR title: `docs: align HireTrack planning and technical guidance with AWS`.
PR review evidence should link AWS-DOC-01 and Issue #26, report these checks and
limitations, and distinguish confirmed provider direction from open service
choices and unverified deployment. No independent review is claimed here.
