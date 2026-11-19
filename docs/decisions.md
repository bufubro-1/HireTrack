# HireTrack — ortak karar ve inceleme kuyruğu

**Son yerel tarama:** 25 Ekim 2026<br/>
**Durum:** Aşağıdaki maddeler kaynak belgelerde açık olarak kayıtlıdır. Bu liste
hiçbir önerinin ortak onaylandığı veya bir PR reviewer'ının GitHub'da atandığı
anlamına gelmez.

Ortak kararlar ve bekleyen insan incelemeleri, bunlara bağlı uygulama işlerinden
önce ele alınır. PM haftalık kontrolünde önceliği ve hedef tarihi netleştirir.
Bir madde ancak tarihli karar/inceleme bağlantısı, etkilenen sözleşme veya test
güncellemesi ve ilgili sahiplerin onayı kaydedildiğinde kapatılır.

## COURSE-DEADLINE-01 — Software Testing Report postponed to 29 November 2026 — 19 November 2026

**Status** — Schedule update recorded at PM Efe Emin Uzundemir's (`@bufubro-1`) direction.

**Tracking** — [#76](https://github.com/bufubro-1/HireTrack/issues/76), [#78](https://github.com/bufubro-1/HireTrack/issues/78).

- The course Software Testing Report deadline is updated from **22 November 2026 23:59** to **29 November 2026 23:59** (Europe/Istanbul).
- Active schedule and planning references ([syllabus](CMPE331/syllabus.md), [charter](CMPE331/CHARTER.md), [Gantt chart](CMPE331/gantt_chart.plantuml), [project plan](PROJECT_PLAN.md), [personnel plan](PERSONEL_PLAN.md), [Week 7 plan](reports/weekly_plan/WEEK_07_PLAN.md), [Week 7 backlog](reports/backlog/WEEK_07_BACKLOG.md), and the [16 November delivery checklist](../HireTrack_DELIVERY_TODO_2026-11-16.md)) reflect the revised 29 November deadline.
- Historical dated snapshots (including prior TA contribution reports, 6 November AWS transition/WBS entries, and the remediation audit baseline) remain preserved unchanged. Other course deadlines (24 November Peer Scoring 2, 30 November Codebase submission) are unchanged.
- **Process alignment and direct-to-`main` exception (19 November 2026):** `AGENTS.md` was updated alongside this deadline change to codify single-independent-approval, security/integrity-first review triage (blocking regardless of P2 label while deferring cosmetic/edge-case P2/P3 as follow-ups), decoupled base-staging vs worker/audit/SES rollouts, concise Issue decisions for low-risk reversible choices, and daily 15-minute PR clearing. Because the revised deadline and workflow rules immediately affect all active PRs, PM Efe Emin Uzundemir (`@bufubro-1`) explicitly authorized a Section 5 / F03 exception to commit and push these 11 documentation files directly to `main` without waiting for pre-merge independent review, while preserving the unrelated working-tree edit in `.github/pull_request_template.md`. Independent team visibility and follow-up review remain open.

## AWS-SHARED-05 — Operator-controlled cleanup for the synthetic demo — 18 November 2026

**Status** — PM direction selected by Efe Emin Uzundemir (`@bufubro-1`).
Emirhan approved the direction on the original revision, Kaan requested
assessment-inventory clarifications and Umut requested changes to the
maintenance and storage boundaries. The revised record is pending re-review.
Implementation and execution require separately scoped approval and verification.
[PR #170](https://github.com/bufubro-1/HireTrack/pull/170)

**Tracking** — [#146](https://github.com/bufubro-1/HireTrack/issues/146),
with the worker enablement gate in [#98](https://github.com/bufubro-1/HireTrack/issues/98)
and runtime coordination in [#75](https://github.com/bufubro-1/HireTrack/issues/75)
and [#144](https://github.com/bufubro-1/HireTrack/issues/144).
Requirements include UC-03, FR-18 and NFR-04–06. See the
[requirements](REQUIREMENTS.md) and [fenced publication decision](#del-03-02-d01--fencing-the-assessment-publication-pointer-commit--12-november-2026).

The worker inserts completed or uncertain assessments before the conditional
application update that publishes the pointer. A crash after insertion or
publication refused by the fence, including at lease expiry, can leave an
unreferenced assessment. A failed processing result creates no assessment.
A single deletion pass can miss a later insert.

| Approach | Tradeoff |
| --- | --- |
| A. Operator-controlled cleanup in a maintenance window | Selected for the synthetic demo. The operator pauses writes affecting the cleanup scope and verifies that they have settled before taking inventory. The pause lasts through deletion and verification. |
| B. Concurrent deletion with a MongoDB transaction | Lets unrelated applications continue processing. It requires a shared deletion fence across assessment writes and deletion, worker changes and concurrency verification on the target Atlas setup. |

### Maintenance window

- Before inventory, block new writes that can affect the approved scope. Pause
  worker claims and confirm every worker process is stopped on every host.
  Check for outstanding worker leases and allow recorded leases to expire,
  with a clock-skew margin. Block new API writes affecting the scope, including
  upload initiation and completion, and drain in-flight requests. Keep these
  controls in force until verification passes.
- Account for previously issued S3 PUT grants for active and retired uploads.
  Verify that the grants are no longer usable, through expiry or an effective
  storage-side block, and that PUT requests already accepted by S3 have
  settled. A legacy entry with unknown PUT expiry requires independent
  evidence that its grant cannot write.
- Verify that outstanding MongoDB writes have settled on the server. A client
  timeout or stopped process alone cannot establish that a write did not take
  effect. Use server-side evidence of settlement or a verified server-side
  operation bound with a safety margin. Abort before inventory if quiescence
  across MongoDB and S3 cannot be verified.

### Assessment references and S3 inventory

- With the current schema, an assessment is unreferenced when no
  application's `resume.assessment_id` equals its `_id`. The current reader
  also checks `application_id` and `run_id` before returning the result. Use
  `(application_id, run_id, attempt)` to match an assessment to its attempt.
  An earlier attempt of the same run may be eligible when the pointer names a
  later attempt and no application references the earlier assessment. Report
  assessments with missing or invalid attempt identity as unresolved and
  preserve them. The synthetic inventory can use a full collection scan
  with the current runtime indexes.
- Preserve all references held by retained applications. The current schema
  has one pointer and no assessment history field. Fail closed on
  unrecognized `resume` fields and update the cleanup rules and acceptance
  tests with any new reference field, including retained reanalysis history
  under [#100](https://github.com/bufubro-1/HireTrack/issues/100).
  Immediately before deleting each assessment, recheck that no application
  still references it.
- For full application retention cleanup, record the S3 inventory before
  removing the application from MongoDB. Capture the verified
  `resume.object_key` and `resume.object_version`, the current `_upload` key
  and any `rejected_version`, and all `_retired_uploads` keys and recorded
  rejected versions. Include pending or retired keys that have no recorded
  version ID. Assessment documents carry no S3 key or version. Use the
  application and its upload records to identify the keys, then enumerate
  versions and delete markers for each exact in-scope key.
- Record unresolved keys, versions or grants explicitly. Defer deletion for
  affected applications until the inventory is resolved, and treat any
  unresolved entry as incomplete cleanup. Check that retained applications
  do not reference a version before approving its deletion. For
  assessment-only cleanup, preserve the application's resume and verify that
  its exact S3 version remains available.

### Authorization, recovery and retention

- Use a separately authorized, least-privileged operator identity for the
  approved data and storage scope. Restrict `s3:ListBucketVersions` and
  `s3:DeleteObjectVersion` to the operator. Keep S3 listing, deletion and
  administration outside the runtime identity. Automatic expiration of
  current or noncurrent object versions requires separate review.
- Save a sanitized manifest before deletion. Record only the approved
  application, run, attempt and assessment identifiers, exact S3 keys and
  version IDs (including any in-scope delete markers), counts and outcomes.
  Exclude resume or candidate content, credentials and signed URLs.
- Delete the approved MongoDB records first, then delete S3 objects and
  markers by exact key and `VersionId`. A key-only delete can leave the
  version in place and add a marker. On interruption, keep the write
  controls in force and retry the same manifest idempotently. Before
  resuming writes, verify MongoDB and the exact S3 version listings
  independently and verify that retained references still resolve.
  Completion evidence covers the manifest. Atlas backups and S3 versions
  outside the approved scope are outside that evidence.
- Apply the existing SDD-D01 retention decision to synthetic application
  data 30 days after the final demo, once the demo date is recorded. The
  earlier AWS-SHARED-05 entries left retention open. The 30-day decision
  covers synthetic application data only. Orphan-specific cleanup timing and
  real-candidate retention remain open. The maintenance procedure still
  needs a reviewed trigger and approved operator access before execution.
  [SDD-D01](#sdd-d01--accepted-behavior-and-data-design--10-november-2026)

### Owners and acceptance evidence

| Owner | Review and delivery handoff |
| --- | --- |
| Efe | Coordinate the decision and own the scoped data/API work, including how API writers are blocked and drained. Record each domain response, blocker and ETA in #146. |
| Emirhan | Own the operating procedure, stop and settlement evidence, outstanding PUT grant checks, operator access, exact-version S3 inventory and partial-failure recovery. Use application resume and upload fields for the storage handoff. Target 24 November 2026 for a reviewable procedure and scoped operator IAM proposal, per the review on #170. |
| Kaan | Own assessment inventory and matching. Contribute synthetic fixtures for a crash after insert, a stale or expired publication, an earlier attempt of the same run, a server-side insert after client timeout and missing attempt identity. Hand off storage references through the application records to Emirhan. |
| Umut | Independently verify synthetic cases for an upload already in flight while the worker is stopped, a late worker insert, verified/rejected/retired uploads including legacy unknown PUT expiry, and a retained resume during assessment-only cleanup. Cover partial deletion between stores, idempotent retry, preservation of live references and sanitized evidence. |

The upload-in-flight case must show that inventory and deletion cannot
start while an API write or S3 PUT can still affect the scope. The legacy
grant case must show that missing expiry evidence blocks completion.
Assessment-only verification must confirm that the original version ID
still resolves. Kaan's ETA is pending confirmation of the rules in #146.
Umut's independent verification depends on a reviewed procedure and a
separately authorized synthetic environment.

Record exact revisions, environment, commands, outcomes and reviewer
dispositions in #146 and the current owner reports. Use synthetic data and
sanitized evidence. Link separately approved implementation and verification
work to #98. Worker enablement remains a separate PM decision after the
required evidence and owner reviews.

## AI-DELIVERY-01 — Transport and reanalysis decisions — 16 November 2026

**Status:** PM ACCEPTED; domain-owner review PENDING; implementation and live
acceptance NOT ESTABLISHED by this record.

**Authority:** Efe Emin Uzundemir (`@bufubro-1`) explicitly accepted all six
recommendations in the task conversation on 16 November 2026 and previously
requested a PR for Emirhan and Kaan to review. This records Efe's acceptance
only. Their independent approval must be established by their recorded PR
reviews; it is not inferred from ownership or reviewer assignment. No
conversation permalink is available.

**Tracking:** [DEL-03-03 #99](https://github.com/bufubro-1/HireTrack/issues/99)
and [DEL-03-04 #100](https://github.com/bufubro-1/HireTrack/issues/100), parent
[#70](https://github.com/bufubro-1/HireTrack/issues/70); runtime coordination
[#142](https://github.com/bufubro-1/HireTrack/issues/142),
[#144](https://github.com/bufubro-1/HireTrack/issues/144) and
[#75](https://github.com/bufubro-1/HireTrack/issues/75). Requirements:
UC-03/06, FR-06–08/16/18 and NFR-04–07.

**Relationship to prior decisions:** SDD-D01 already requires a new
run/assessment version for each human-requested reanalysis, preserved previous
results, and dated last-successful output alongside a newer pending/failed
run. DEL-03-02-D01 already requires pointer-only publication, strict lease
expiry and the initial 180/600/3/45 worker policy. The decisions below select
implementation directions within those boundaries. Historical entries remain
unchanged; no newest-document fallback is restored.

### 1. Provider transport — select HTTPX

Use a small HTTPX-backed transport behind the existing `Transport` interface,
composed only by the separate worker. `httpx==0.28.1` is already hash-pinned in
`backend/requirements.lock`; move its existing declaration from the development
section of `requirements.txt` to runtime classification without upgrading the
package or regenerating unrelated dependencies. Coordinate this scoped change
with #144; a wider runtime/development dependency split remains separate.

Alternatives considered: the Google SDK adds a dependency tree and requires
adapter integration; standard-library HTTP avoids another package but requires
more custom connection, deadline and bounded-response code. HTTPX preserves the
current adapter boundary with the smallest scoped change.

- Validate database, exact-version storage and explicitly selected provider
  configuration before claiming work. Missing configuration starts no claim
  loop; a real runtime must not fall back to `MockProvider`.
- Preserve the accepted **45-second total bound per provider call**, including
  response reading. HTTPX connect/read/write/pool timeouts alone do not establish
  an overall deadline. Require a cancellation/termination mechanism and tests
  for stalled and slow incremental responses; checking the clock only after a
  blocking operation returns is insufficient evidence.
- Keep retry ownership in the existing stage policy. Add no transport-level
  retry multiplier. Preserve the separate 180-second lease, 600-second attempt
  window and three total worker attempts; policy validation alone does not
  establish runtime enforcement.
- Use HTTPS, reject redirects, bound response size and map errors to sanitized
  project exceptions. Deliver the key through the reviewed runtime-secret
  arrangement, send it in a header, and exclude it from URLs, persistence and
  logs. Store no raw prompts, resumes or provider responses in evidence.

### 2. Provider verification — separate offline delivery from bounded live checks

Review transport implementation and offline tests first, while runtime/secret
preparation proceeds separately. Do not hold the code review until every live
prerequisite exists, or call offline success provider acceptance.

Efe accepts the following proposed initial smoke-test envelope: one entirely
synthetic Turkish resume and one entirely synthetic English resume, with at most
**12 API requests in total**, counting model discovery/verification, processing
and every retry. Stop on the first `429`; do not switch automatically to paid
usage or another model. Record only sanitized model/version, timing and status
metadata. This small smoke test is not full language-quality or matching
acceptance.

Actual execution still requires Kaan and the runtime owner's recorded
authorization, verified free-quota/account configuration, secure key delivery
and the separately applicable runtime permissions. The stop-on-429 rule applies
to this smoke test; it does not silently redefine the general stage-retry policy.
This documentation change executes no hosted request and enables no worker.

The official reference documents `generativelanguage.googleapis.com` and the
`x-goog-api-key` header. Discovery through the Models API must still verify the
target generation/embedding IDs and account access. Retain the existing target
IDs as unverified targets until that evidence exists; no model substitution is
approved here.

### 3. Reanalysis persistence — retain the existing collections and explicit references

Keep `applications` and `ai_assessments`, with distinct references for the active
logical run and the last successfully published assessment. Preserve previous
published assessments and their provenance. Defer a separate `ai_runs`
collection: it offers a uniform run ledger but adds collection/index and
cross-document consistency work beyond this selected implementation direction.

The exact field names and API schema require the implementation review. Each
published-result reference must independently identify its assessment, run,
application and verified input version. Retain the applicable job-criteria,
model, prompt, schema and embedding/index versions needed to interpret it.

The current reader matches `resume.assessment_id` to the active `resume.run_id`.
That reader must be deliberately extended for a prior successful run; merely
changing the active run ID while keeping the old pointer cannot implement this
decision. Preserve server-side authorization and application/run/input identity
checks. Missing or inconsistent references return a safe unavailable/anomaly
state, without borrowing another document's score.

Only a fenced, successful owning-application publication may make a result
visible or add it to published history. Insertion into `ai_assessments` alone is
not publication: stale/crashed attempts can leave orphan documents that neither
the current reader nor history may expose. New runs and failures must not
overwrite previous published results. Existing uncertainty rules remain visible;
this record introduces no new confidence threshold or automatic hiring action.

### 4. API/UI handoff — one coherent result-and-run response

Extend the assessment response to carry the dated last-successful published
result and the latest run's status together. A separate detailed-history endpoint
may be proposed later; it is not required or approved by this decision. Separate
result/status endpoints were considered but increase frontend request and state
coordination for the immediate handoff.

Display result date/version and a distinct newer pending/processing/failed state.
When the displayed result used an older PDF or job-criteria version, identify that
provenance explicitly; never label it as an assessment of the new input. A newer
failed attempt must not masquerade as a successful fresh result. Preserve scoped
staff reads, uncertainty and the candidate's existing exclusion from AI results.

Efe, Kaan and Barkin must settle the exact OpenAPI/frontend contract and review
the integration under #92/#100. Barkin's confirmation remains pending; requesting
Emirhan/Kaan review of this record does not establish frontend approval.

### 5. Concurrency — one active logical analysis per application

Permit one active logical run per application. An authorized replay of the same
reanalysis operation returns that run without creating another; a different
operation while a run is active returns `409`. Admission must be atomic and
preserve existing authentication and server-side resource scope. The precise
reanalysis role/endpoint contract still requires owner review; this record
grants no new role capability.

Transient worker/stage retries remain within the same logical run. A separately
accepted human reanalysis creates a new run/version. Fence late workers from
publishing into a newer run. Parallel model/prompt comparisons were considered
but defer them because they require additional publication-priority, cancellation,
cost and UI rules. AI work never changes human pipeline state or candidate
transition notifications, including `Offer` and `Rejected`.

### 6. Semantic matching — quality-gated 768-dimensional starting candidate

Use the existing target `gemini-embedding-001` with **768 dimensions as the
initial candidate**, conditional on actual account access and synthetic TR/EN
quality evidence. Compare with 1536 or 3072 only through a reviewed follow-up if
the initial quality is insufficient; higher dimensionality is not presumed to
improve this project's results. Model migration is a separate decision.

Request the dimension explicitly, apply and verify the model's required
normalization for reduced-dimensional output, and pin model/dimension/text
preparation/index versions together. Embed minimized structured profile/job
information using a compatible model and embedding-space configuration. Query
vectors and the Atlas index must agree on dimensionality; do not compare vectors
from incompatible versions or silently truncate inputs without a reviewed policy.

Apply server-side authorization scope to matching queries, not merely to frontend
display. Keep semantic similarity distinct from deterministic `score_v1`; introduce
no new hiring threshold. Missing model access/index or incompatible versions must
produce a visible unavailable/anomaly state rather than fabricated matches.
Atlas index setup and privileges require Emirhan's review and separately
authorized execution; this decision creates no index and changes no grant.

### Owner review and required implementation evidence

| Owner | Required review / follow-up | Current evidence |
|---|---|---|
| Efe (`@bufubro-1`) | Product/API/data direction and coordination | Accepted the complete six-part package in the 16 November task conversation; this PR is its reviewable record. |
| Kaan (`@kaant7`) | Transport, cancellation/error mapping, reanalysis publication/provenance, embeddings and quality | Independent PR approval pending; responsible for identifying implementation deliverables and actual checks. |
| Emirhan (`@Emoli22`) | Runtime dependency classification, secret delivery, deadline enforcement, Atlas indexes/permissions and cost boundaries | Independent PR approval pending; live configuration and execution not established. |
| Barkin (`@magicontroll`) | Exact result/status API and frontend handoff | Confirmation pending under #92/#100; no approval inferred. |
| Umut (`@umuterginkaya`) | Independent negative, recovery, concurrency and language/matching acceptance | Future evidence, not a test result from this decision. |

Required evidence before implementation acceptance includes offline transport
timeouts/slow responses/body limits/error sanitization; no-claim startup on missing
provider/storage; replay/concurrent admission and stale publication; reanalysis
success/failure with preserved input/version provenance; missing/cross-application/
cross-run pointers; failed-new-run UI states; scoped normalized matching and
version mismatch; unchanged human state/notifications. Disclose exact source,
commands, PASS/FAIL/SKIP counts, CI selection and mocked versus real-service scope.

The 18 November feature gate is at risk in Kaan's existing checkpoint. These
decisions do not invent a new ETA or reduce scope; owners must report realistic
delivery and dependencies in #99/#100 and their current weekly reports. PR review,
implementation approval, merge, live execution and worker enablement remain
distinct decisions. No Issue/acceptance/remediation checkbox is closed here.

**References:** [Kaan's transport proposal](https://github.com/bufubro-1/HireTrack/issues/99#issuecomment-6894710755),
[reanalysis checkpoint](https://github.com/bufubro-1/HireTrack/issues/100#issuecomment-6894716083),
[HTTPX timeouts](https://www.python-httpx.org/advanced/timeouts/),
[Gemini API keys](https://aistudio.google.com/docs/api-key),
[Models API](https://aistudio.google.com/api-reference/models),
[Gemini embeddings](https://aistudio.google.com/docs/embeddings),
[MongoDB vector search](https://www.mongodb.com/docs/search/query/operators-collectors/vectorsearch/).
Public documentation establishes reference behavior, not access or measured
quality in HireTrack's account.


## AWS-REGION-01 — Confirmed Stockholm staging Region

**Region selection:** Confirmed on 13 November 2026 by PM Efe Emin
Uzundemir (`@bufubro-1`): [dated decision evidence](https://github.com/bufubro-1/HireTrack/pull/116#pullrequestreview-5890352534).
**Documentation:** This alignment remains subject to independent PR review;
Region confirmation is separate from implementation authorization and live acceptance.
**Tracking:** #101, parent #75; related #26, #81, #102 and #72.

**DEL-05 handoff:** Emirhan (`@Emoli22`) owns the region-specific SES/runtime
configuration review under #102, coordinated with Efe for #72 backend
composition. Verify regional identities, IAM access and service configuration
before authorized integration. This is the same Stockholm decision recorded
in the DEL-05 task conversation, not an additional region decision.

### Canonical decision and scope

Use `eu-north-1` (Stockholm) for the current HireTrack AWS course demo and
rehearsals. `AWS-REGION-01` is the canonical identifier already used in
#75, #81, #101 and #102. The initial PR label `AWS-REGION-2026-11-13` is
superseded by this identifier; it does not represent a second decision.

The existing confirmed Issue records supersede Frankfurt **for the Region
selection only**. Preserve the accepted same-origin EC2 frontend/API,
separate worker, private versioned S3, Atlas, SecureString, ECR/OIDC, SES
sandbox and 14-day operational-log boundaries. No Atlas relocation, migration,
provisioning, deployment, resource deletion or paid-plan upgrade is authorized
by this Region decision.

### Rationale and evidence

- The user selected Stockholm; Efe confirmed it in the linked PM review and
  current AWS-REGION-01 Issue records. The Region-choice discrepancy is resolved.
- The retained Arm64 smoke host, dedicated SSM profile, security group and
  private ECR API/web repositories already reside in Stockholm. Reuse avoids
  an unnecessary cross-Region rebuild while preserving historical evidence.
- Read-only checks on 13 November verified the expected account, the
  `t4g.small` host stopped in `eu-north-1a`, no public IPv4, zero ingress and
  no tagged HTTPS Elastic IP. IMDSv2, Standard CPU credits and encrypted 20 GiB
  gp3 were confirmed; these are preflight facts, not full staging acceptance.
- Free Tier was FREE/ACTIVE with USD 159.87 remaining credit at the check.
  This is not proof of cumulative project spending or future free operation.
- Historical sources: [Week 6 evidence](https://github.com/bufubro-1/HireTrack/blob/e538f21ede49023fa8be253ba73e2d53a2f889ab/docs/reports/emirhan/WEEK_06_REPORT.md)
  and [handoff](https://github.com/bufubro-1/HireTrack/blob/e538f21ede49023fa8be253ba73e2d53a2f889ab/docs/reports/emirhan/CONTINUE_ON_NEW_COMPUTER.md).

### Operating boundaries and remaining alignment

Retain one active host at most, rehearsal windows of at most two hours and
USD 160 project budget through 31 December 2026. Recheck actual cost, credit
eligibility, capacity and cross-cloud Atlas latency before a live release.
If capacity fails, evaluate another Stockholm Availability Zone under the
single-active-host boundary; preserve the stopped host/disk until separately
authorized inventory and replacement validation. No available capacity is
claimed by this decision.

Current delivery Issues already contain Efe's confirmed Region record. Align
remaining current architecture/reference wording through reviewed follow-up
work; preserve historical Frankfurt/GCP records. Public trusted HTTPS/renewal,
scoped Atlas `ok/connected`, real S3 upload, same-revision worker and recovery
remain separate acceptance gates. No Issue acceptance checkbox is closed here.

## AUDIT-DELIVERY-01 — Canonical audit decisions — 16 November 2026

**Tracking:** #89 / DEL-06-01, parent #73; FR-18, UC-04/05/07/08 and NFR-05/06.
**Status:** PM ACCEPTED; Emirhan/Kaan/Umut independent review PENDING;
implementation and runtime acceptance unverified.

Efe Emin Uzundemir explicitly accepted choices 1A/2A/3A/4A in the 16 November
task conversation and requested review by the relevant owners. Use an independent
bounded audit materialization command; assign stable IDs to new source events and
derive reproducible legacy identities without rewriting embedded history; model
`management_command` explicitly; record safe per-event failures while continuing
valid events without silently acknowledging incomplete work.

Retain SDD-D01's canonical append-only `audit_records`, atomic owning-document
intents and metadata-only privacy boundary. Replays leave existing canonical rows
unchanged; mismatched identities/payloads are visible inconsistencies, never an
overwrite. Preserve known actor/source meaning and do not invent historical
human operator identities or copy uncontrolled source/exception content.

The [canonical audit handoff](architecture/CANONICAL_AUDIT_DELIVERY.md) records
alternatives, source/schema gaps, owner review requests and required crash/replay/
privacy/immutability evidence. Efe owns #89; Emirhan reviews runtime/permissions,
Kaan AI producer identity/provenance and Umut independent QA. Reviewer assignment
does not establish approval. Schema/ID compatibility and operational setup remain
implementation-review requirements; no code, data migration, retention deletion,
new reader role, cloud change, process enablement or merge is authorized here.


## SDD-REVIEW-01 — Decision attribution — 14 November 2026

**Tracking:** SDD-01 / DEL-01 / [Issue #68](https://github.com/bufubro-1/HireTrack/issues/68).
This dated clarification names the people responsible for the decisions in
SDD-D01 and AWS-MVP-01 in response to the [TA review of PR #62](https://github.com/bufubro-1/HireTrack/pull/62#pullrequestreview-5902684086).
The recorded 10 November report-design acceptance was given by **Efe Emin
Uzundemir, Project Manager**. It did not establish independent approval from
the other domain owners. Original dated records below remain historical evidence.

| Design area | Decision owner / required domain approver | Recorded approval or review evidence |
|---|---|---|
| EC2, S3, secrets, release, logging and cost | Emirhan Sandal (DevOps, Cloud and Security); Efe Emin Uzundemir (PM/API/data coordination) | Efe's report-design acceptance: [AWS-MVP-01](#aws-mvp-01--accepted-course-demo-deployment-design--10-november-2026) and [SDD-D01](#sdd-d01--accepted-behavior-and-data-design--10-november-2026). Emirhan's independent approval of that complete package is not established here. |
| Pipeline states, role scope and interview/scorecard rules | Oğuzhan Yıldırtan (Workflow Engineer); Efe Emin Uzundemir (API/data integration) | Efe's [SDD-D01 target-design acceptance](#sdd-d01--accepted-behavior-and-data-design--10-november-2026). Oğuzhan's independent approval of the complete report is not established here. |
| Upload integrity and version identity | Efe Emin Uzundemir (API/data); Emirhan Sandal (storage/security); Kaan Efe Taş (PDF/AI input) | Efe's SDD-D01 target-design acceptance. [Kaan's 11 November response](https://github.com/bufubro-1/HireTrack/pull/55#pullrequestreview-5858013344) supports exact-version reads and rechecking integrity; it is not full storage/security approval. |
| Durable worker, AI models, retries and result versions | Kaan Efe Taş (AI Pipeline); Efe Emin Uzundemir (API/data); Emirhan Sandal (runtime/security) | Efe's SDD-D01 target-design acceptance. [Kaan's scoped response](https://github.com/bufubro-1/HireTrack/pull/55#pullrequestreview-5858013344) supports recoverable work and existing stage-retry rules; pipeline integration, numeric runtime limits and provider suitability remain separate review/measurement work. |
| Notification semantics and SES delivery | Oğuzhan Yıldırtan (workflow events); Emirhan Sandal (provider/runtime); Efe Emin Uzundemir (API/data) | Efe's SDD-D01 target-design acceptance; complete domain-owner approval is not established here. |
| Retention, candidate access and canonical audit | Efe Emin Uzundemir (data/API); Emirhan Sandal (security/storage); Kaan Efe Taş (AI-derived data) | Efe's SDD-D01 target-design acceptance. Kaan's scoped inventory response does not approve retention periods. |
| Frontend integration and UI states | Barkın Yılmaz (Frontend); Efe Emin Uzundemir (API/auth) | [Barkın's 10 November review](https://github.com/bufubro-1/HireTrack/pull/55#pullrequestreview-5848808832) approves the specified frontend verification gates, not every decision in the later report. |
| Test design, negative cases and quality evidence | Umut Ergin Kaya (QA and Test Automation); relevant implementation owner | Efe's SDD-D01 performance target is a target only. Umut's complete report approval and measured acceptance are not established here. |

Domain responsibility identifies whose approval is required; it is not evidence
that approval was given. Any later approval must cite that person's dated,
scoped decision or review. TA design approval and permission to merge are
separate from all entries above.

**Region alignment:** AWS-REGION-01, confirmed by Efe Emin Uzundemir on
13 November, supersedes the original Frankfurt (`eu-central-1`) selection with
Stockholm (`eu-north-1`) for the course demo. [PM confirmation](https://github.com/bufubro-1/HireTrack/pull/116#pullrequestreview-5890352534)
and [the canonical record at verified main](https://github.com/bufubro-1/HireTrack/blob/a6dc0c6365a09fb2736b0ecafc69196f4d704331/docs/decisions.md#aws-region-01--confirmed-stockholm-staging-region).
This revision aligns the report/deployment model with that existing decision;
it does not authorize or claim deployment. The original dated records below
retain their historical region values.

## SDD-D01 — Accepted behavior and data design — 10 November 2026

**Source / authority:** The user explicitly accepted the ten recommendations
from the final design discussion, following AWS-MVP-01. This is user approval
of the report's target design, not a claim of independent owner review, working
code, changed OpenAPI, configured providers or deployment. No conversation
permalink is available. Earlier dated alternatives and decisions remain below;
this record resolves the selected report-level questions prospectively.

| Area | Accepted target design | Rationale / boundary |
|---|---|---|
| Pipeline | `Applied -> Screened/Rejected`; `Screened -> Technical Interview/Rejected`; `Technical Interview -> Offer/Rejected`; no exits from `Offer`/`Rejected` | Six forward human transitions, no skipping/reopening. Replay of the same operation creates no additional effects; a competing state change returns target `409`, an invalid state pair `422`. AI and scorecards never initiate transitions. |
| Roles | Recruiter manages organization jobs/applications and alone assigns interviewers. Hiring manager reads the single organization's applications but transitions only applications for jobs explicitly assigned to that manager. Interviewer access is assignment-scoped, with own scorecard submission. Administrator has identity/role management and audited administrative reads, no pipeline transitions. Candidate has verified own-status access, no AI results. | Separate read scope from decision authority. Relevant-job assignment is checked server-side. This resolves the earlier UC-05 assignment conflict for the target report; source contracts still need later alignment. |
| Scorecard | Fixed criteria: technical knowledge, problem solving, solution reasoning and technical communication; integer 1–5 plus short written justification per criterion. Draft editable; submitted version immutable. Recruiter-authorized reopening creates a new version and preserves the old. | Predictable demo/review schema. No automatic hiring threshold or newly invented aggregate score. |
| Upload | Direct private S3 upload; unique object key, signed create-only condition and S3 versioning. Verify actual size/MIME/PDF signature/SHA-256 and persist the exact verified VersionId for worker reads. Upload-start secret 30 minutes from application creation; URL 10 minutes and completion token 15 minutes from initiation. | Grants are application/object-scoped and stored as hashes. URL reuse is not single-use authorization. Existing GCS wire fields remain unchanged pending a separate implementation task. |
| Durable work / outbox | Persist the verified reference and pending work intent atomically in the owning application document. Worker uses a renewable time-bound claim and rejects stale ownership. Transition state and audit/notification intents share an atomic owning-document write; dispatchers materialize canonical records using stable event IDs. | Single-document atomicity without adding a queue service. Interrupted work is reclaimed; repeated work must not create duplicate results/events. Lease timing and executable schema remain implementation details. |
| Notifications | One event per successful allowed human transition. Use SES sandbox with verified sender and demo recipients. Message contains status and safe tracking information only. At most two retries after an initial attempt, only when failure is known; ambiguous acceptance is visible and held for human reconciliation. | No domain purchase required for verified email identities. Sandbox is a restricted demo boundary, not unrestricted applicant delivery. Provider failure never reverses a human transition. |
| Retention / candidate access | Delete synthetic application data 30 days after the final course demo, including PDFs/versions, profile, embedding, scorecards and related notification/audit data. Keep course documentation and sanitized test evidence separately. Own-status email code: 10 minutes, at most 5 incorrect attempts; own-read token: 15 minutes. | Record the final-demo date before scheduling deletion. Real-candidate policy is not approved. Codes/tokens are hashed, scoped, never logged; application ID alone grants no access. |
| Audit | Separate append-only `audit_records` is the target canonical query source; embedded outbox entries are delivery intents. Preserve existing embedded `_audit` history; do not silently rewrite it. | Actor/action/time/entity/safe references and AI versions only. Normal operations cannot edit audit; authorized retention deletion is separate. |
| AI / result versions | Target `gemini-3.6-flash` and text embedding `gemini-embedding-001`, retaining synthetic-only use. Every reanalysis creates a new run/assessment version. Default display is the last successful assessment with date/version and separate visible status of any newer failed/pending run. | No silent stale-result presentation. Account quota/access and TR/EN adequacy remain untested. Deterministic `score_v1`, advisory output and uncertainty rules are preserved. |
| Delivery / quality | ECR image registry; CloudWatch Logs with 14-day retention; first administrator through a one-time management command, no public signup/default password. Metadata API performance target: p95 <= 1 second with 10 concurrent users for 5 minutes; AI processing measured separately. | Accepted design choices/targets, not installed services, executed commands or achieved measurements. |

**Owner reviews / follow-up:** Efe coordinates product/API/data; Oğuzhan reviews
roles/workflow/scorecards, Kaan AI/worker/versions, Emirhan cloud/security/cost,
Barkın UI states and Umut negative/failure/acceptance scenarios. Their review is
not inferred from this conversation. The [Software Design Report](CMPE331/SOFTWARE_DESIGN_REPORT.md)
and [design models](design/README.md) carry the current design. Numeric limits
and SES/ECR/CloudWatch choices here supersede the corresponding open items in
AWS-MVP-01 for this report. Existing requirements, OpenAPI, historical personal
reports and remediation checkboxes are unchanged; contract alignment and all
implementation/live acceptance remain separate work.

## NOTIFY-DELIVERY-01 — SES dispatch decisions — 16 November 2026

**Tracking:** #90 / DEL-06-02, parent #73; runtime #75/#102; UC-08,
FR-15/18 and NFR-04–06. **Status:** PM ACCEPTED; Emirhan's independent
runtime/security review PENDING; implementation and live acceptance unverified.

Efe Emin Uzundemir explicitly accepted options 1A/2A/3B/4A in the 16 November
task conversation and requested Emirhan's PR review. Reuse the reviewed SES
client factory behind separate candidate-code/status senders; run an independent
notification process on the same EC2 host; target explicit
`pending/sending/accepted/unknown/failed` states; provide audited operator-command
reconciliation before considering a new management UI.

Preserve SDD-D01's atomic human transition/audit/intent, stable event identity,
safe status/tracking content and at most three total attempts only for applicable
known non-acceptance. Unknown acceptance is held, not automatically resent.
SES acceptance is not mailbox delivery; no `delivered` state, new hiring authority
or automatic transition is introduced. The AI-worker hold remains separate.

The [SES delivery and runtime handoff](architecture/SES_NOTIFICATION_DELIVERY.md)
records alternatives, rationale, target state meanings, compatibility limits,
Emirhan's requested review and implementation evidence. Efe owns #90;
Emirhan runtime/IAM/configuration, Umut independent QA and Barkin API/UI
alignment remain separate owner responsibilities. No owner's approval is inferred.

This record changes no code, tests, OpenAPI, dependencies, CI, cloud resources,
data or historical reports. A configuration/legacy-data plan, runtime permissions,
live test window, independent reviews and acceptance evidence remain pending.
No deployment, email send, migration, process enablement, merge or Issue closure
is authorized by this documentation change.


## AWS-MVP-01 — Accepted course-demo deployment design — 10 November 2026

**Later design resolution:** SDD-D01 above supplies the subsequently approved
provider/registry/logging choices and behavior/security policies. The following
record preserves what was accepted at the earlier AWS-only discussion.

**Decision source:** The user reported **USD 160 in AWS credits**, confirmed
classroom/demo-only operation, and identified the existing Atlas location as
**GCP / Belgium (`europe-west1`)**. The user then accepted the revised deployment
recommendations and explicitly confirmed **self-hosting through an AWS public
IP address**. These are user-approved design choices, not independent team
review, verified credit eligibility, resource provisioning or live acceptance.
No direct conversation permalink is available.

**Accepted target:** One AWS EC2 host runs the Dockerized FastAPI API, built
React frontend and a separate PDF/AI worker. Frontend `/` and API `/v1` share
one public-IP HTTPS origin; purchasing a domain is unnecessary. Frankfurt
(`eu-central-1`) is selected, with a **2 vCPU / 4 GiB RAM starting candidate**
subject to rehearsal measurements, account availability and a cost estimate.
Use private S3 for PDFs, Parameter Store `SecureString` for runtime secrets,
MongoDB-backed durable job records for the separate worker, and GitHub Actions
with OIDC and version-identifiable container images. Retain Atlas in GCP Belgium;
connect using TLS, a scoped database user and an explicitly allowed stable
server egress IP. There is no Atlas migration or cross-cloud VPC peering decision.

**Operating boundary:** Run the host for rehearsals/classes rather than promise
continuous availability. A single host is an accepted demo tradeoff; persisted
jobs must survive restarts and be safely reclaimed without duplicate runs.
Public-IP HTTPS requires a publicly trusted IP certificate and automated
renewal. The reverse proxy/ACME client, exact IP allocation, instance SKU,
budget/credit expiry and eligibility, image registry, log service/retention,
grant lifetimes and operational limits still need implementation detail or
owner confirmation. Earlier numeric suggestions are not automatically policy.
The existing GCS API draft and deployment workflow still need reviewed AWS
adaptation; no current endpoint, header or CI behavior is changed here.

**Ownership / next evidence:** Efe coordinates/API/data; Emirhan owns cloud,
security and cost feasibility; Barkın reviews same-origin frontend; Kaan
reviews worker/PDF integrity; Umut verifies negative paths and interruption
recovery. Record their reviews and live acceptance separately. Current details,
tradeoffs and acceptance gates are in the [AWS transition record](architecture/AWS_TRANSITION.md)
and [Software Design Report](CMPE331/SOFTWARE_DESIGN_REPORT.md). SDD-01 records
this decision without closing AWS-01/02, DEP-01 or remediation checkboxes.

## Açık ortak kararlar

### DEL-03-02-D01 — Fencing the assessment publication (pointer commit) — 12 November 2026

Written in English under the project language policy. Tracking:
[#98](https://github.com/bufubro-1/HireTrack/issues/98) (DEL-03-02), parent
[#70](https://github.com/bufubro-1/HireTrack/issues/70); related AWS-SHARED-06 and
AWS-SHARED-05 below. **Decision point requested by the PM: 14 November 2026.**
**Initial status (12 November; historical):** direction recommended, conditions
recorded, not implemented and not approved by every owner. A recommendation is
not an approval. See the **14 November PM confirmation and enablement hold** below
for the current PM decisions and remaining gates.

**Problem.** The worker commits only through a conditional update on `applications`
(lease ID and status), but `read_assessment` takes the newest `ai_assessments`
document for the application and run, independently of the claim. Once the pipeline
runs inside the worker, an insert by a stale attempt could shadow the accepted result.
(Static inspection on `main` `b6db386`; see `backend/app/resume_processing.py` and
`backend/app/application_workflow.py`.)

**Options considered.**

| Option | Summary | Assessment |
|---|---|---|
| A | Unique `{application_id, run_id}`, insert once | The first writer wins even when it is the stale one; a stale failure would block a later success. |
| B | Check the lease, then insert | Keeps a check/insert race and the shadowing problem. |
| **C** | Each attempt inserts an immutable assessment document; only the fenced `applications` update publishes its ID | **Recommended direction.** Separates storing an attempt's result from publishing the authoritative one; no transaction or dependency. |
| D | Multi-document transaction | Needs a replica set; the target Atlas setup is unverified and the tests use mongomock. |

**Initial direction and conditions (12 November; historical).**

| # | Condition | Owner | Status |
|---|---|---|---|
| 1 | The pointer is set only by the conditional `applications` update, in the same write as the result, status and audit metadata, checking application, logical run, current lease ID and `processing` status. A failed conditional write publishes nothing and leaves application audit and attempt history unchanged. | Kaan (worker) | Proposed; not implemented |
| 2 | For a worker-managed run, no pointer means no committed assessment. A missing, invalid or mismatched referenced document yields a safe unavailable/anomaly response, never a newest-document fallback. The reader validates that the referenced document belongs to both the requested application and its active resume run, and exposes no fit rating when the result is missing or invalid (workflow review by Oğuzhan on this PR). The existing role/scope checks and advisory-only filtering stay. | Efe (read side, `application_workflow.py`) | Proposed; not implemented |
| 3 | Legacy handling. Kaan's position: no production worker has run and all data is synthetic, so remove the fallback entirely and make the seeded fixtures (`test_uc03_assessments.py`, `test_application_workflow.py`) publish through the pointer. | Efe, with the authors of those tests | **Open: needs Efe's confirmation** |
| 4 | Expiry boundary. Kaan's position: agree with the strict rule from the [AWS-SHARED-06 review](architecture/AWS_UPLOAD_WORKER_REVIEW.md): publication requires `lease_expires_at > commit time`, and equality counts as expired. This matches the renewal and stale-cleanup checks (renewal requires `> now`, cleanup requires `<= now`). Long stages therefore must renew before publishing. | Kaan / Efe / Emirhan | **Open: Efe and Emirhan to confirm**; clock source and skew are Emirhan's |
| 5 | Index: non-unique `ai_assessments(application_id)`; pointer lookup uses `_id`. Created through a controlled setup step under [#75](https://github.com/bufubro-1/HireTrack/issues/75); the worker role does not get index-creation privileges. Stored ID types must be consistent across writer, reader and cleanup. | Emirhan / Efe | **UNVERIFIED**: Atlas roles and the setup step are not confirmed |
| 6 | Orphans. Within #98: show that abandoned or stale attempt documents cannot be served, do not block recovery, and can be identified by application and run; keep payloads minimized (no raw resume text, prompts or provider responses). | Kaan | Proposed |
| 7 | Deletion and late writes (an insert after a `delete_many(application_id)`), periodic orphan cleanup, its owner and retention bounds are **not decided here**; they belong to AWS-SHARED-05, with deletion-test evidence from Umut. No retention duration or background service is approved. | Efe / Emirhan / Kaan / Umut | Open, separate |

Ownership split proposed by the PM-requested assessment: Kaan implements worker
insertion and publication, Efe owns the read-side change. They are tested as one
integration contract, and the worker is not enabled while the reader can still expose
an arbitrary newest result.

**Required integration evidence** (synthetic fixtures, deterministic interleavings):

- a current worker publishes; a stale worker inserts later but cannot replace the pointer or change the returned assessment;
- a crash after the insert and before the pointer commit leaves no visible result, and reclaim or retry keeps the logical run and can publish;
- a worker-managed run with no pointer, a missing target, and a target belonging to another application or run never falls back to the newest document;
- a wrong or replaced lease, and the chosen expiry boundary, reject publication without changing application result, audit or attempt history;
- negative role and scope reads remain denied;
- across successful publication, stale publication and a crash before publication, the application's human-controlled state and its transition and notification history stay unchanged (AI processing audit may still be recorded separately); an AI result or failure never initiates Offer or Rejected and never creates a candidate status notification (workflow assertion requested by Oğuzhan).

**Initial decision boundary (12 November; historical).** No numeric lease or retry bound, retention period,
Atlas role, index creation, deployment or provisioning is approved here. The lease
renewal helper ([PR #110](https://github.com/bufubro-1/HireTrack/pull/110)) is reviewed
separately and does not complete #98. This entry changes no Issue checkbox or Project
status. The outcome of conditions 3, 4 and 5 is to be recorded in this entry when the
owners respond.

#### PM confirmation and enablement hold — 14 November 2026

**Decision authority and evidence.** Efe Emin Uzundemir (`@bufubro-1`) explicitly
accepted the recommendations in the Codex-assisted discussion on 14 November and
requested a PR recording his acceptance and why the worker must remain disabled.
This PR is the reviewable repository record of that instruction. It records the
PM's decision only; it does not claim Emirhan's operational confirmation, another
owner's approval, implementation completion or permission to enable the worker.
The dated update below supersedes the initial status above only where stated.
Tracking: [#98](https://github.com/bufubro-1/HireTrack/issues/98), parent
[#70](https://github.com/bufubro-1/HireTrack/issues/70); UC-03, FR-05–08/18 and
NFR-06, with AWS-SHARED-05/06 and runtime coordination under
[#75](https://github.com/bufubro-1/HireTrack/issues/75).

**Accepted decisions and ownership.**

1. **Remove the newest-document fallback entirely (condition 3: PM confirmed).**
   The reader must use `resume.assessment_id` and match the referenced document's
   application and active `run_id`. An absent, malformed, missing or mismatched
   pointer must return a safe unavailable/anomaly response without a fit rating;
   it must never select another document by recency. Preserve server-side RBAC,
   scope checks and advisory-only filtering. Efe owns the reader change in
   `backend/app/application_workflow.py` and coordinates pointer-based synthetic
   seeds in `backend/tests/requirements/test_uc03_assessments.py` and
   `backend/tests/test_application_workflow.py` with the test owners. The target
   is **15 November 2026, Europe/Istanbul**, before worker enablement; this is a
   delivery target, not evidence of completion or a guaranteed merge date. Kaan
   owns worker insertion/publication; both sides require integration evidence.
2. **Use strict expiry (condition 4: PM confirmed; Emirhan confirmation pending).**
   Publication requires `lease_expires_at > now`; equality is expired, even if no
   other worker has reclaimed the job. Evaluate publication time after storing
   the assessment, immediately before the fenced application update. An expired
   lease must not be revived. Emirhan must confirm the operational clock source,
   clock-skew handling and runtime arrangement under #75 before enablement.
3. **Adopt the following initial MVP policy for implementation and validation.**
   These are PM-accepted starting values, not measured performance guarantees or
   proof that runtime limits are configured and enforced.

   | Parameter | Accepted initial value | Meaning |
   |---|---|---|
   | `lease_seconds` | **180 seconds** | Renewable claim; renewal cannot revive an expired lease. |
   | `max_lease_seconds` / maximum attempt runtime | **600 seconds** | Ceiling from the start of each worker attempt, across all stages; runtime termination/cancellation must also be enforced and verified. |
   | `max_attempts` | **3 total worker attempts** | Includes the initial attempt and at most two reclaims/retries under the same logical run; not three additional retries. |
   | Provider-call timeout | **45 seconds per call** | Must bound each call used by a stage, including optional embedding; transport behavior must be verified. |

   Worker attempts advance only when pending work is first claimed or a
   `PROCESSING_INTERRUPTED` failure is reclaimed (expired lease, unavailable
   storage or an unexpected error). A provider, schema or PDF failure after its
   applicable stage-level retries is terminal and is not reclaimed. Three total
   worker attempts therefore do not give those failures three full pipeline tries.

   The current worker renews before each stage, not during a blocking stage. With
   three transient provider attempts and the existing 2- and 8-second backoffs,
   the call-and-backoff budget is `3 × 45 + 2 + 8 = 145 seconds` **per provider
   stage**, leaving 35 seconds within that 180-second lease window for other work.
   Three provider stages, including optional embedding, can consume 435 seconds
   in total; renewal before each stage is needed to span multiple lease windows.
   PDF parsing and masking currently have no enforced time bound. Neither the
   35-second stage margin nor fitting the whole attempt within 600 seconds is
   established: verify parsing, masking, storage, database waits and scheduling
   overhead as well. This is a sizing rationale, not a tested upper bound.
   The existing stage-level retry policy remains separate: transient failures
   allow three total attempts, schema mismatch two, and deterministic failures
   are not retried. The 600-second ceiling is per worker attempt, not an overall
   deadline for all three worker attempts. The existing ten-minute stage-staleness
   constant alone does not enforce runtime cancellation.

   **Explicit implementation task — policy wiring (Kaan/Emirhan, #98/#99/#75):**
   configure the worker's 180/600/3 values and the 45-second provider-call timeout,
   then validate enforcement with Umut's interruption, boundary and recovery
   tests. As verified on main `144189925358f4e402c8b7619751894b3ab0db3b`, after
   [PR #125](https://github.com/bufubro-1/HireTrack/pull/125), `GeminiProvider`
   defaults to 30 seconds (configurable up to 120), while the worker receives `lease_seconds`,
   `max_lease_seconds` and `max_attempts` as caller arguments without a settings
   object. This documentation change does not wire or enforce the accepted values.

**Why the worker must remain disabled.** Worker-side publication was merged in
[#124](https://github.com/bufubro-1/HireTrack/pull/124), reviewed head
`3171959eff0241204631a206d81409a18c90b13e`, merge/main baseline
`71b6d44b89cbbbf0341016cfd628923b6cfe05f4`. That merge does not complete #98.
At this baseline `read_assessment` still selects the newest assessment for a run
and ignores the published pointer. A stale attempt, or a crash after insertion
but before publication, can leave an uncommitted document that this reader would
serve. Enabling the worker would therefore defeat the publication fence.

Keep the worker disabled until the coordinated owners record reviewed evidence
for these remaining gates:

- **Reader and integration — Efe/Kaan, with Umut:** merge the pointer-only reader
  and updated seeds; cover absent/invalid/missing/cross-application/cross-run
  pointers, a stale insert after a valid publication, crash-before-publication,
  negative RBAC/scope reads and unchanged human hiring state/notifications.
- **Runtime policy — Kaan/Emirhan, with Efe/Umut:** confirm clock/expiry behavior;
  configure and verify 180/600/3 and the 45-second call bound, including retries,
  long stages, deadline enforcement, interruption and restart recovery.
- **Index and privileges — Emirhan/Efe, #75 (condition 5 remains UNVERIFIED):**
  verify a controlled setup of non-unique `ai_assessments(application_id)`,
  consistent ID types and the actual Atlas role. The worker must not receive
  index-creation privileges merely to use the index.
- **Concurrency and repeatable verification — Kaan/Umut/CI owner:** supply real
  MongoDB worker competition, lease-renewal/reclaim and stale-publication evidence.
  The CI baseline omits `test_del0302_assessment_worker.py` and
  `test_del0302_lease_renewal.py`; record explicit coverage before acceptance.
  Historical green tests, including general MongoDB checks, do not by themselves
  establish real worker concurrency acceptance or validate the new policy values.
- **Orphans and deletion — Efe/Emirhan/Kaan/Umut, AWS-SHARED-05:** establish how all
  application assessments are removed, including late inserts after deletion,
  cleanup ownership and retention bounds, with deletion/recovery evidence. This
  decision does not select a retention duration or approve a cleanup service.
- **Live provider path — Kaan/Emirhan, #99/#75:** before live-provider enablement,
  verify transport, model access/quota, timeout enforcement and synthetic-data
  worker integration. A transport skeleton or mock result is not live evidence;
  real candidate data remains subject to the existing provider approval boundary.

**Handoff and limits.** This is a documentation-only confirmation. It changes no
code, runtime configuration, dependencies, CI controls, cloud resources, Issue
acceptance checkboxes or Project status. AI remains advisory and cannot initiate
Offer or Rejected. Independent human review is still required. Record this PR,
the reader PR, exact tested revisions/environments/commands/results and remaining
owner confirmations in #98 and the responsible owners' current weekly reports;
make a separate, explicit enablement decision after the gates are satisfied.

### AWS-TEAM-01 — Ortak AWS entegrasyon kararları — 6 Kasım 2026

**Durum: Proposed / ilgili sahiplerin görüşü bekleniyor.** Kullanıcı, Emirhan'ın
[PR #54](https://github.com/bufubro-1/HireTrack/pull/54) hazırlığındaki ortak
kararların diğer ekip üyeleriyle ayrı bir PR üzerinden ele alınmasını istedi.
Bu kayıt soruları ve önerileri incelemeye açar; teknik seçim, test istisnası,
dağıtım veya ekip onayı vermez. Tarihsel kararlar ve bireysel sahiplik korunur.

**İnceleme bazı:** PR #54 head'i `f03f0148fd44478b8e47440b5d46817d2bf3c9b4`;
güncel `main` plan bazı `37462eca5b7ab635210ee8a681a473c7ff4fbcd6`.
[PR #54 raporu](https://github.com/bufubro-1/HireTrack/blob/f03f0148fd44478b8e47440b5d46817d2bf3c9b4/docs/architecture/AWS_TRANSITION.md#L28)
`eu-north-1`, Lambda/HTTP API/ECR, CloudFront/özel S3 ve sentetik ilk staging
tasarımını kaydediyor; bunlar PR'daki öneri/karar beyanlarıdır, ortak kabul veya
oluşturulmuş kaynak kanıtı değildir. İlk aşama IAM korumalı tek health rotası
ve mock frontend içerir; Atlas ve OIDC ertelenmiştir. [AWS-01 planı](PROJECT_PLAN.md)
ise IAM/OIDC ve Atlas `ok/connected` kabulü ister. Bu kapsam farkı aşağıdaki
AWS-SHARED-01/02/08 ile açıkça çözülecek; smoke başarısı tam kabul sayılmayacak.

#### Karar tablosu

Tüm satırların mevcut durumu **Proposed / onay bekliyor**. Tek takip sorumlusu
görüşleri toplar; ortak karar sahiplerinin yerine onay vermez. Sayısal sınırlar
ancak ilgili sahip tarafından gerekçesiyle kararlaştırılır; boş alanlara
uydurulmuş varsayılan değer atanmaz.

| ID / bağlantı | Karar sorusu ve mevcut durum | Seçenek / inceleme önerisi (onay değil) | Tek takip sorumlusu; gerekli karar/inceleme sahipleri | Hedef / kapı | Kabul ve yanıt kanıtı |
|---|---|---|---|---|---|
| **AWS-SHARED-01** / AWS-01, W4-06, #26, [#53](https://github.com/bufubro-1/HireTrack/pull/53) | Sekiz mevcut 404 test hatası varken ilk sentetik dağıtımın kapısı nedir? PR #54, tam backend test kapısını açık tutuyor. | Seçenekler: bütün kapılar sağlanana kadar dağıtımı bekletmek veya yalnız IAM-health/mock smoke için açıkça kaydedilmiş dar kapsamlı istisna. Öneri: smoke istisnası ancak Efe/Umut kararıyla; tam AWS-01/ürün kabulü ve asıl test beklentileri korunur. | **Efe**; Umut QA ve Emirhan deploy incelemesi. İstisna Efe/Umut kararı bekler. | **6 Kasım, ilk dağıtım öncesi** | Seçilen kapı, gerekçe, tam komut/commit ve gerçek PASS/FAIL/SKIP/PENDING; istisna varsa kapsamı/süresi/onay bağlantısı. #53'ün merge'i tek başına hata çözümü veya dağıtım izni değildir. |
| **AWS-SHARED-02** / DEP-01, AWS-01 | Lambda'dan Atlas'a hangi ağ ve secret aktarımıyla bağlanılacak? İlk smoke DB bağlantısını içermiyor. | Emirhan uygulanabilir ağ/egress seçeneklerini maliyetleriyle karşılaştırsın; Efe ile TLS, sınırlı DB kullanıcısı ve Secrets Manager/runtime sürüm erişimi belirlensin. Öneri: global allowlist açmadan doğrulanabilir bağlantı; uygun yol yoksa DEP-01 açık kalsın. | **Emirhan**; Efe API/veri kararı, Umut negatif erişim testi. | **6 Kasım öneri/plan kaydı; tam AWS-01 kabulü öncesi doğrulama** | Ağ yolu ve maliyet gerekçesi, secret erişim/rotasyon yaklaşımı, deploy/runtime yetki ayrımı, `ok/connected` ve yetkisiz erişim reddi. URI/parola/token kayda yazılmaz. |
| **AWS-SHARED-03** / AWS-02, FR-16, NFR-04 | Mock frontend hangi API rotaları, JWT akışı ve origin'lerle canlı moda geçecek? İlk HTTP API yalnız IAM-health sunuyor. | Öneri: incelenmiş canlı uçlar hazır olana kadar mock modu korunur; mevcut FastAPI JWT/server RBAC sınırı korunarak gerekli rotalar ve açık CORS origin'leri tanımlanır. Tarayıcıya kalıcı AWS kimliği verilmez; IAM-health login yerine geçmez. | **Barkın**; Efe API/auth, Emirhan gateway/CORS, Umut kabul testi. | **AWS-02 canlı entegrasyonu öncesi; 13 Kasım ara teslimi** | Rota/origin/build ayarı listesi ve karar; login, 401/403, rol/kaynak reddi ve SPA deep-link testi; aynı kaynak SHA'sı, sır içermeyen frontend yapılandırması. |
| **AWS-SHARED-04** / R-01, R-06, W2-D02/D03, AWS-02 | S3 upload/completion, GCS başlık/generation sözleşmesinin güvenlik garantilerini nasıl koruyacak? URL/token süreleri ve retry/abuse sınırları açık. | İnceleme önerisi: imzalı koşullu create-only yükleme ve doğrulanmış nesne sürümüne bağlı completion/çıkarım; eşdeğer alternatif varsa garantisi ve testleriyle karşılaştırılsın. Efe/Emirhan başlık, sürüm bağlama, süre/retry sınırlarını kararlaştırsın; 5.000.000 bayt ve MIME/PDF imzası/SHA-256 koşulları korunur. | **Efe**; Emirhan güvenlik, Kaan PDF/AI, Barkın istemci, Umut negatif/tekrar testleri. | **AWS-02 sözleşme ve canlı upload kabulü öncesi; 13 Kasım** | İncelenmiş OpenAPI/istemci değişikliği, açık sayısal süre/sınırlar; expired/tampered grant, başka başvuru, overwrite, geçersiz/büyük PDF, checksum ve yinelenen completion testleri. Bu PR mevcut API şemasını değiştirmez. |
| **AWS-SHARED-05** / R-02, AWS-02 | PDF ve tüm nesne sürümleri, profil/embedding, audit ve erişim kayıtları ne kadar tutulacak; silme kim tarafından nasıl doğrulanacak? | Öneri: veri türü/ortam bazında gerekçeli süre, silme/anonimleştirme akışı ve sorumlu kaydedilsin; onaylanana kadar sentetik veri sınırı korunsun. GCS'nin boş snapshot'ı veya CloudWatch'un yedi günlük ayarı tüm veriler için retention kararı değildir. | **Efe**; Emirhan depolama/güvenlik, Kaan AI verisi; ilgili veri sahibi onayı ve Umut silme testi. | **Canlı upload kabulü ve gerçek veri kullanımından önce; AWS-02 karar takibi 13 Kasım** | Veri türü/sürüm bazlı süre tablosu, silme yetkisi ve doğrulama kanıtı; kişisel veri veya ham sağlayıcı içeriği karar kaydına eklenmez. |
| **AWS-SHARED-06** / NFR-06, AWS-02/03 | Lambda'da PDF/AI işi timeout, response sonrası durma ve yeniden denemede nasıl korunacak? İlk template yalnız 15 saniyelik health smoke hedefliyor. | Seçenekler: sınırları ölçülmüş istek içi yürütme veya kalıcı iş kaydıyla dayanıklı asenkron yürütme. Öneri: uzun PDF/AI işleri için kalıcı durum ve toparlanabilir yürütme; kuyruk/worker servisi ve sayısal timeout/retry sınırları Kaan/Efe/Emirhan incelemesi olmadan kesinleştirilmez. | **Kaan**; Efe veri/API, Emirhan runtime/maliyet, Umut hata testleri. | **AWS-02 tasarımı/uygulaması 13 Kasım; AWS-03 canlı hata testleri 16–20 Kasım** | Seçilen yürütme yaklaşımı, gerekçe ve sınırlar; kesintide başvurunun korunması, görünür hata/yeniden işleme ve duplicate run üretmeme kanıtı. `BackgroundTasks` tek başına dayanıklılık kanıtı değildir. |
| **AWS-SHARED-07** / R-04, FR-09/10/15/18, AWS-02/03 | Yeniden deneme/kesinti, insan geçişinin audit ve bildirim yan etkilerini nasıl etkiler? | Öneri: yetkili insan geçişi ve kalıcı audit/bildirim olayı için tekrar güvenli yaklaşım; outbox/dedup seçeneği ve eşzamanlılık davranışı Oğuzhan/Efe/Emirhan tarafından kararlaştırılsın. AI'nın Offer/Rejected veya başka geçiş başlatamaması korunur; bildirim sağlayıcısı yalnız AWS'ye geçildiği için değiştirilmez. | **Oğuzhan**; Efe API/veri, Emirhan yürütme/bildirim altyapısı, Umut kabul testi. | **13 Kasım entegrasyon kararı; 16–20 Kasım canlı workflow kabulü** | Karar ve sözleşme bağlantısı; tek başarılı geçiş/tek uygun olay, eşzamanlı/tekrar istekleri, teslim hatasının görünürlüğü ve AI içeriği sızdırmayan mesaj testi. |
| **AWS-SHARED-08** / AWS-01–05, AWS-PLAN-02 | Yeni staging seçimi, maliyet ve eksik kabul maddeleri ortak takvime nasıl bağlanacak? Free plan/pozitif kredi beyanı bütçe/uyarı onayı değildir. | Öneri: Emirhan kapsam/maliyet/uyarı ve kredi tükenmesi önerisini sunar; Efe etkilenen sahiplerle AWS-01 kalanlarını ve AWS-02/03 etkisini planlara işler. Seçilmiş staging servisleri ve daha geniş uygulama hedefi ayrı belirtilir. Ücretli plana geçiş, GCP kapatma ve veri taşıma otomatik onaylanmaz. | **Efe**; Emirhan bulut/maliyet, Barkın/Kaan/Oğuzhan/Umut kendi teslim etkileri. | **6 Kasım kapsam/maliyet kararı; ilk kaynak/dağıtım öncesi ilgili onay; 13 Kasım ara teslimi izlenir** | Bütçe/izleme önerisi ve onay bağlantısı; kalan iş için sorumlu/tarih/kanıt, güncel Charter/personel/proje/WBS/PERT/Gantt uyumu. Beklenen tarihler tamamlanma beyanı değildir. |

#### Kişi bazlı beklenen görüş

- **Efe:** ürün/API/veri ve takvim koordinasyonu; AWS-SHARED-01/04/05/08 için karar/öneri, diğer ortak maddeler için alan görüşü. PR yazarı hesabından kendi PR'sine approval verilmez; Efe'nin insan kararı tarihli beyan/yorum olarak kaydedilir.
- **Emirhan (`Emoli22`):** AWS-SHARED-02 başta olmak üzere IAM/OIDC, ağ, secret, upload güvenliği, runtime/maliyet ve GCP geri dönüş/ayrı kapatma kararına teknik öneri. Kendi alanındaki seçimleri gerekçesiyle, ortak seçimleri gerekli sahiplerin yanıtıyla kaydeder.
- **Barkın (`magicontroll`):** AWS-SHARED-03 ve 04 için canlı UI/API, CORS, imzalı başlıklar ve kullanıcıya gösterilen hata davranışı.
- **Kaan (`kaant7`):** AWS-SHARED-06 ve 04/05 için PDF/AI yürütme, doğrulanmış nesne, veri minimizasyonu ve saklama etkisi.
- **Oğuzhan (`OuzhanYldrtan`):** AWS-SHARED-07 için durum/audit/bildirim yan etkileri ve insan karar sınırı.
- **Umut (`umuterginkaya`):** AWS-SHARED-01 başta olmak üzere test kapısı, tüm ilgili negatif/tekrar/kesinti senaryoları ve gerçek sonuç/kabul ayrımı.

Hesapların repo reviewer erişimi bu hazırlıkta doğrulandı; reviewer isteği
görüş veya onay değildir. Her kişi yalnız kendi alanındaki maddeleri
yanıtlayabilir; tek bir genel Approve tüm ortak kararları kapanmış yapmaz.

#### Yanıt ve kapanış biçimi

Her yanıt şu alanları içerir: **karar ID'si; seçilen seçenek veya karşı öneri;
gerekçe; etkilenen API/kod/plan/test; takip sorumlusu ve tarih; gerekli diğer
sahiplerin görüşü; karar/review/test bağlantısı**. Yanıt gelmeyen madde açık
kalır; bir öneri başka üyenin onayı gibi aktarılmaz. Çelişkiler ilgili karar
sahiplerine geri taşınır.

Kayıt ancak gerekli sahiplerin tarihli kararı ve ilgili sözleşme/plan/test
güncellemesiyle kabul edilmiş olarak işaretlenir; gerçek uygulama ve canlı
test kabulü ayrıca kanıtlanır. Bir madde reddedilirse gerekçesi ve sonraki
adımı korunur. PR'nin merge'i tek başına karar veya ürün kabulü değildir.

**Bu PR'nin kabul sınırı:** Sekiz başlığın tek kayıtta, sahip/tarih/kanıt
beklentisiyle görüşe açılması ve ilgili reviewer isteklerinin kaydıdır. Bu PR
uygulama, altyapı, CI, OpenAPI veya haftalık gerçekleşme raporu değiştirmez;
remediation kutuları ve mevcut yerel değişiklikler kapsam dışıdır. Kaynak
gereksinimler: FR-04/05/09/10/15/16/18, NFR-04/05/06/07/09; görevler W4-06/#26,
DEP-01 ve AWS-01–05. Canlı AWS ayarları/dağıtım bu çalışmada incelenmedi.

##### Barkın Yılmaz (`magicontroll`) yanıtı — 6 Kasım 2026

Bu bölüm yalnız frontend alanı (`AWS-SHARED-03` takip sahipliği, `AWS-SHARED-04` istemci incelemesi ve `AWS-SHARED-08` frontend teslim etkisi) için Barkın Yılmaz'ın tarihli görüşünü kaydeder; diğer sahiplerin (Efe, Emirhan, Kaan, Oğuzhan, Umut) karar veya onaylarının yerine geçmez.

**9 Kasım 2026 — PR #55 teknik düzeltmesi:** Aşağıdaki AWS-SHARED-03
base URL, rota ve fallback açıklamaları Emirhan'ın review'u doğrultusunda
güncellendi; bu düzeltme Barkın veya diğer sahipler adına yeni onay değildir.
[6 Kasım yanıtının özgün kaydı](https://github.com/bufubro-1/HireTrack/blob/8d60c1b18f7299dee83493cde70adafb53569010/docs/decisions.md)
korunur. Kabul senaryoları aşağıdaki tarihli ek kayıttadır.

- **AWS-SHARED-03 (Canlı UI/API rotaları, JWT akışı, CORS ve build ayarları):**
  - **Seçilen seçenek / öneri:** İncelenmiş canlı uçlar staging'de doğrulanana kadar ilk sentetik smoke aşamasında `VITE_USE_MOCKS=true` korunur; canlı entegrasyon modunda (`VITE_USE_MOCKS=false`) mevcut FastAPI JWT bearer (`Authorization: Bearer <access_token>`, yalnız bellek içi/RAM) ve sunucu tarafı RBAC sınırı korunarak tanımlı `/v1` rotaları açılır. Tarayıcıya hiçbir kalıcı AWS kimliği verilmez; IAM-health rotası kullanıcı girişi yerine geçmez.
  - **Gerekçe:** Frontend istemcileri (`frontend/src/auth.ts`, `jobs.ts`, `requisitions.ts`, `applications.ts`) `VITE_API_BASE_URL` verilmezse `http://localhost:8000/v1` kullanır; `/v1` API yol önekidir. Canlı staging build'inde `VITE_USE_MOCKS=false` ile birlikte `/v1` ile biten gerçek HTTPS API base URL'si açıkça verilmelidir; localhost varsayılanı staging ayarı değildir. API Gateway / FastAPI katmanında istemcinin çağırdığı şu **10 uç** ve CORS başlıkları açılmalıdır:
    - Açık/aday uçları: `GET /v1/jobs`, `GET /v1/jobs/{job_id}`, `POST /v1/applications`, `POST /v1/applications/{application_id}/resume-upload-initiation`, `POST /v1/applications/{application_id}/resume-upload-completion`.
    - Personel uçları: `POST /v1/auth/login`, `GET /v1/auth/me`, `GET /v1/requisitions`, `POST /v1/requisitions`, `POST /v1/requisitions/{requisition_id}/publish`. Login sonrasında `/auth/me` başarılı olmadan oturum kurulmaz; logout istemci belleğindeki oturumu temizler, HTTP logout çağrısı yapmaz.
    - Sözleşme ayrımı: Önceki listedeki `PATCH /v1/requisitions/{requisition_id}` mevcut istemcinin çağrısı değildir. OpenAPI'deki bu ek uç gateway kapsamına alınırsa **10 istemci ucu + 1 sözleşme ucu = 11 uç** olarak ayrıca kaydedilir; istemci smoke testinin 10 uçluk kapsamına dahil edilmez.
    - API CORS: Frontend origin'i (`http://127.0.0.1:5173` ve CloudFront/Amplify staging origin'i) için `GET, POST, PATCH, OPTIONS` ve `Authorization, Content-Type, X-Application-Upload-Secret, X-Upload-Completion-Token` istek başlıklarına izin verilmelidir.
    - CloudFront/Amplify SPA yönlendirmesi: Yalnız bilinen istemci rotalarının `GET/HEAD` navigasyonları `/index.html` (`200 OK`, `text/html`) olarak çözülmelidir; `/jobs/:id`, `/jobs/:id/apply` ve `/staff` deep-link örnekleridir. Dağıtım genelinde 403/404 → 200 HTML dönüşümü yapılmaz; `/v1/*` API yanıtları, eksik JS/CSS/diğer asset'ler, bilinmeyen yollar ve erişim reddi yanıtları fallback dışında kalır. Dinamik rota eşleştirmesi dosya/asset yollarını kapsamamalıdır.
  - **Etkilenen API/kod/plan/test:** `frontend/src/auth.ts`, `frontend/src/jobs.ts`, `frontend/src/requisitions.ts`, `frontend/src/applications.ts`, `frontend/src/Application.tsx`, `frontend/src/LiveRequisitions.test.tsx`, `frontend/src/LiveApplication.test.tsx`, `docs/frontend/FRONTEND_HANDOFF.md`.
  - **Takip sorumlusu ve tarih:** Barkın Yılmaz (`magicontroll`), 6 Kasım 2026 (istemci hazırlığı tamamlandı; AWS-02 canlı staging doğrulaması hedefi: 13 Kasım 2026).
  - **Gerekli diğer sahiplerin görüşü:** Efe (API/auth rota onayı), Emirhan (API Gateway/CloudFront/CORS yapılandırması), Umut (canlı 401/403, rol/kaynak reddi ve SPA deep-link kabul testi) — **bekleniyor**.
  - **Karar/review/test bağlantısı:** Hafta 4 PR [#51](https://github.com/bufubro-1/HireTrack/pull/51) (`cdf1b26`) ve Hafta 5 dalı `origin/feature/w5-candidate-application-upload` (`39b181a`, Vitest `62/62 PASS`).

- **AWS-SHARED-04 (S3 imzalı yükleme başlıkları, create-only/sürüm bağlama ve istemci hata/retry davranışı):**
  - **Seçilen seçenek / istemci inceleme görüşü:** İstemci tarafında sağlayıcıdan bağımsız (provider-agnostic) başlık iletimi ve yalnızca bellek içi (in-memory) secret/token saklama modeli seçildi ve uygulandı.
  - **Gerekçe:**
    - `frontend/src/applications.ts` içindeki 3 adımlı istemci, `POST /v1/applications/{application_id}/resume-upload-initiation` yanıtındaki `upload_headers` sözlüğünü doğrudan imzalı `PUT` isteğine iletir (`Content-Type: application/pdf` varsayılanıyla birleştirerek). Böylece backend GCS (`x-goog-if-generation-match: 0`) yerine S3 imzalı koşullu başlıkları (`If-None-Match: *`, `x-amz-checksum-sha256` veya `x-amz-meta-*`) döndürdüğünde frontend kod değişikliği gerekmez; yalnızca S3 bucket CORS kuralının frontend origin'inden `PUT` metoduna ve imzalı `upload_headers` başlıklarına izin vermesi gerekir.
    - İstemci gönderim öncesi `application/pdf`, `0 < size <= 5_000_000` bayt ve Web Crypto `SHA-256` (`computeResumeSha256`) doğrulamasını uygular.
    - `upload_secret` ve `completion_token` yalnızca bileşen belleğinde (`useRef`) tutulur (`localStorage`/`sessionStorage` yazımı sıfırdır).
    - Depolama (`PUT` `503`/ağ hatası) veya tamamlama (`401`/`409`/`422`/`503`) hatasında `Application.tsx` yeni bir `POST /v1/applications` çağrısı yapmaz (mükerrer başvuruyu önler); `Edit details` düğmesini gizleyip yalnızca `Retry resume upload` (`Özgeçmiş yüklemeyi tekrar dene`) sunar ve `401` durumunda bellek içi `upload_secret` ile yeni imzalı URL ister. Kullanıcıya yalnızca güvenli hata mesajı (`detail` / `error.message`) gösterilir; imzalı URL veya iç hata izleri ekrana yansıtılmaz.
  - **Etkilenen API/kod/plan/test:** `frontend/src/applications.ts`, `frontend/src/Application.tsx`, `frontend/src/LiveApplication.test.tsx` (6 kontrat testi: 201→PUT→202, 503 retry, 401 token yenileme, >5 MB ve 422 TR hata gösterimi, AbortController iptali).
  - **Takip sorumlusu ve tarih:** Takip sorumlusu Efe; frontend istemci incelemesi: Barkın Yılmaz (`magicontroll`), 6 Kasım 2026 (AWS-02 hedefi: 13 Kasım 2026).
  - **Gerekli diğer sahiplerin görüşü:** Efe (OpenAPI S3 başlık/sürüm sözleşmesi ve süre/retry sınırları), Emirhan (S3 bucket policy/CORS ve imzalı URL güvenliği), Kaan (doğrulanmış S3 nesne sürümü üzerinden PDF/AI okuma), Umut (negatif/tekrar kabul testleri) — **bekleniyor**.
  - **Karar/review/test bağlantısı:** `origin/feature/w5-candidate-application-upload` (`39b181a`, `frontend/src/LiveApplication.test.tsx`, `62/62 PASS`).

- **AWS-SHARED-08 (Ortak takvim, maliyet ve 5–9. hafta frontend teslim etkisi):**
  - **Seçilen seçenek / teslim etkisi görüşü:** AWS-PLAN-02 takvimi (`AWS-01` 6 Kasım, `AWS-02` 13 Kasım, `AWS-03` 16–20 Kasım, `AWS-04` 23–27 Kasım, `AWS-05` 30 Kasım) frontend açısından ek efor veya takvim kayması yaratmadan uygulanabilir durumdadır.
  - **Gerekçe:** Hafta 4 personel auth/requisitions (`#51` / `cdf1b26`) ve Hafta 5 canlı aday başvuru + imzalı PDF yükleme istemcisi (`39b181a`) tamamlanmıştır. Hafta 6–7 canlı personel aday listeleme, aşama geçişi (`POST /v1/applications/{id}/stage-transitions`), mülakat/analitik ve karar kapısı ekranları mevcut API sözleşmesi üzerinden ilerleyecek olup AWS-02/03 kapılarıyla uyumludur.
  - **Etkilenen API/kod/plan/test:** `docs/PROJECT_PLAN.md`, `docs/PERSONEL_PLAN.md`, `docs/planning/WBS.md`, `docs/frontend/FRONTEND_HANDOFF.md`.
  - **Takip sorumlusu ve tarih:** Takip sorumlusu Efe; frontend teslim etkisi onayı: Barkın Yılmaz (`magicontroll`), 6 Kasım 2026.
  - **Gerekli diğer sahiplerin görüşü:** Efe, Emirhan, Kaan, Oğuzhan, Umut — **kendi alanları için bekleniyor**.
  - **Karar/review/test bağlantısı:** `origin/feature/w5-candidate-application-upload` (`39b181a`, `docs/reports/barkin/WEEK_05_REPORT.md`).

##### AWS-SHARED-03 — Review kabul senaryoları — 9 Kasım 2026

[Base URL](https://github.com/bufubro-1/HireTrack/pull/55#discussion_r4515049171),
[rota listesi](https://github.com/bufubro-1/HireTrack/pull/55#discussion_r4515049183)
ve [SPA fallback](https://github.com/bufubro-1/HireTrack/pull/55#discussion_r4515049194)
yorumları için güncel kabul beklentileri:

1. **Build ve rota envanteri:** Barkın/Efe, aynı kaynak SHA'daki dört Axios
   istemcisiyle yukarıdaki 10 çağrıyı eşleştirir; Emirhan gateway eşlemesini
   kaydeder. Staging build'inin gerçek HTTPS base URL'si `/v1` ile biter;
   tarayıcı istekleri localhost'a gitmez. Ek PATCH rotası açılırsa ayrı
   sözleşme kapsamı ve yetki testi kaydedilir.
2. **Login ve yayımlama smoke:** Sentetik yetkili personelle
   `POST /v1/auth/login` → Bearer token ile `GET /v1/auth/me` →
   `POST /v1/requisitions` → `POST /v1/requisitions/{requisition_id}/publish`
   → açık `GET /v1/jobs/{job_id}` akışı doğrulanır. `/auth/me` başarısızsa
   oturum kurulmaz; eksik/geçersiz token 401, yetkisiz rol 403 üretir ve
   reddedilen yayımlama ilanı değiştirmez. JWT yalnız RAM'de tutulur.
3. **Deep-link pozitif testi:** Bilinen `/jobs/:id`, `/jobs/:id/apply` ve
   `/staff` rotalarının doğrudan açılması/yenilenmesi HTML ve 200 döndürür;
   GET gövdesi uygulamayı yükler, HEAD HTML içerik türünü gövdesiz döndürür.
4. **Fallback negatif testi:** Var olmayan bir JS ve CSS asset'i 403/404
   döndürür; index HTML ile 200 dönmez. Bilinmeyen yol, yetkisiz kaynak,
   API 401/403/404 yanıtı ve istemci yoluna POST da HTML fallback'e girmez.

**Takip:** Barkın istemci/build; Efe API/auth; Emirhan gateway/CORS/fallback;
Umut negatif ve smoke kabulü. **Hedef:** AWS-02 canlı entegrasyonu öncesi,
13 Kasım. Bu senaryolar **PENDING**; canlı AWS testi bu düzeltmede
çalıştırılmadı. Ortam, kaynak SHA, komut ve gerçek sonuçlar PR #55'e ve
ilgili sahibin güncel haftalık raporuna bağlanacak. Düzeltme diğer ortak
AWS kararlarını onaylamaz ve dağıtım izni vermez.

### WF-API-01 — Dört eksik API/test kapsamı — 8 Kasım 2026

Kullanıcı, W5 PR #57 sonrasında açık kalan assessment, pipeline,
scorecard ve notification testlerinin çözülmesini istedi.
Bu ayrı kapsam genişlemesidir; aşağıdaki tarihsel W5 doğrulama kayıtlarını
veya diğer üyelerin ilerlemesini geriye dönük değiştirmez.

- **Kullanıcı tercihi — scorecard:** Testteki `technical_score` ve
  `communication_score` için 1–5 tam sayı, zorunlu `feedback` ve tek,
  değiştirilemez gönderim uygulanması seçildi; ürün önerisi incelemeye sunulur.
- **Kullanıcı tercihi — manager:** Recruiter geçiş yapabilir; manager
  yalnız başvuruya açıkça yetkiliyse yapabilir. Okuma yetkisi yazma
  yetkisi vermez. Yerel temsil `transition_manager_ids` ObjectId listesidir;
  atama yönetimi API'si bu işte eklenmedi ve ayrıca incelemeye sunulur.
- **Geçiş uygulaması:** Oğuzhan'ın altı ileri geçişlik matrisine göre
  state/audit referansı/aday-güvenli notification olayı tek Mongo
  güncellemesinde yazılır. Yarışta `409`, geçersiz çiftte `422`;
  tekrar geçiş ikinci olay üretmez. Administrator ve servis aktörü reddedilir.
  İç insan gerekçesi özel karar kaydındadır; audit ve bildirimde ham metin yoktur.
- **Assessment:** Yalnız mevcut run'ın minimize edilmiş yapılandırılmış
  kaydı okunur; skor mevcut `score_v1` koduyla hesaplanır.
  Eksik/bozuk/unknown kanıt başarılı sonuç gibi gösterilmez.
  Yeni model çağrısı veya otomatik işe alım kararı eklenmedi.
- **Bildirim sınırı:** Kalıcı `pending` olay ve güvenli okuma API'si var;
  sağlayıcı seçimi, teslim, outbox worker ve retry/retention kararı
  Oğuzhan/Emirhan incelemesinde kalır. `pending`, gönderildi demek değildir.

Kullanıcı seçimleri teknik model/atama veya diğer üyelerin review'u
olarak yorumlanmaz. Efe/Oğuzhan/Kaan/Emirhan/Umut ilgili alanlarını
PR #57 üzerinden inceler. AWS başlıkları Emirhan'a ayrılan
[PR #58'de](https://github.com/bufubro-1/HireTrack/pull/58) takip edilir.

### W5-E01–06 — Yerel uygulama ve canlı kabul kapıları — 8 Kasım 2026

AWS-SHARED referansları ayrı [AWS karar önerisi PR #55](https://github.com/bufubro-1/HireTrack/pull/55)
kapsamındadır. Bu W5 teslimi o PR'nin öneri metnini veya onayını içermez.

Kullanıcı, sohbet içindeki Efe W5 tamamlama planının uygulanmasını istedi.
İlk talimat yerel uygulama içindi. Kullanıcı daha sonra W5 görev dalı,
fetch, commit/push ve taslak PR açılmasını ayrıca onayladı; eski
konuşmalardaki deploy yetkileri bu göreve taşınmaz. [W5 raporu](reports/efe/WEEK_05_REPORT.md)
görev/test/karar kanıtlarının güncel kaydıdır.

- **AWS-SHARED-01:** Mevcut CI kapılarına başvuru/upload testleri eklendi.
  Kapsam dışı assessment/pipeline/scorecard/bildirim testleri hâlâ başarısız;
  yeni test istisnası veya dağıtım izni verilmedi.
- **AWS-SHARED-04:** S3 koşullu PUT, checksum ve tam nesne sürümünden okuma
  adaptörü yerelde hazır. Upload sırrı/URL/completion süreleri ve deneme sınırı
  zorunlu ayardır; üretim değeri atanmadı. Efe/Emirhan kararı,
  Kaan/Barkın/Umut incelemesi ve gerçek SDK/bucket doğrulaması açık.
- **AWS-SHARED-05:** Süre veya lifecycle/silme politikası onaylanmış sayılmaz.
  Yenilenen intent'lerin eski nesne referansları cleanup için korunur.
  Gerçek veri ve canlı upload kabulünden önce veri türü/sürüm bazlı politika,
  sorumlu ve silme kanıtı Efe/Emirhan/Kaan/veri sahibi tarafından kaydedilecek.
- **AWS-SHARED-06:** Kalıcı pending iş, süreli worker claim'i, deneme geçmişi
  ve eski worker sonucunu engelleyen koşullu yazma var. Runtime/SDK bileşimi,
  lease/retry değerleri, zamanlama ve canlı toparlanma Kaan/Efe/Emirhan/Umut
  kabulünü bekler; web süreci worker başlatmaz.
- **AWS-SHARED-02/08:** Atlas ağı/secret/OIDC, bütçe ve AWS-01 gerçekleşme
  kanıtı bu görevde doğrulanmadı. 13 Kasım AWS-02 hedefi korunur; Efe/Emirhan
  eksik kapıların takvim etkisini kaydeder.

Okuma için tek kuruluş kararı uygulanmıştır. Interviewer üyeliğinin
`interviewer_ids` ObjectId listesiyle temsili, grant yenilemede eski completion
token'ın iptali ve başvuru başına tek kabul edilmiş resume davranışı bu yerel
uygulamanın inceleme önerileridir; ortak ekip onayı veya canlı kabul değildir.

### AWS-PLAN-02 — Bugün kurulum ve 5–9. hafta uygulama takibi — 6 Kasım 2026

**Kullanıcı yönlendirmesi:** AWS kurulumunun bugün tamamlanması hedefleniyor; implementasyon sürüyor. İstenen çıktı plan dosyalarında görev/bağımlılık boşluğu kalmaması. Bu, kurulumun tamamlandığı veya servislerin seçildiği beyanı değildir; bu belge işi bulut/kod/CI değişikliği çalıştırmaz.

**Takvim ve takip:** [Güncel proje planı](PROJECT_PLAN.md) AWS-01'i **6 Kasım bugün** (Emirhan), AWS-02 upload/runtime entegrasyonunu **6–13 Kasım** (Efe), AWS-03 canlı kalite kapısını **16–20 Kasım**, test raporunu **22 Kasım** (Umut), AWS-04 demo/geri dönüş/freeze'i **23–27 Kasım**, kabulü **29 Kasım** (Emirhan; Efe koordinasyon), AWS-05 teslimi **30 Kasım** (Efe) olarak izler. Personel/WBS/PERT/Gantt aynı ID ve kapılara bağlanır; önceki haftalar korunur. Hafta 5'in API geliştirme, yerel/sentetik test ve CI teslimleri devam eder.

**Karar kapısı:** Efe/Emirhan servis, bölge, erişim ve bütçeyi bugün kurulum öncesinde kaydeder; Barkın frontend/API, Kaan PDF/AI, Umut test etkisini inceler. AWS-01 mevcut çalışan sürümün altyapı/health/erişim kabulüdür; AWS-02 gerçek upload entegrasyonu ve AWS-03 tüm ürünün canlı kabulünden ayrıdır. Geçersiz veya eksik kanıt başarı sayılmaz. Bugünkü kurulum veya 13 Kasım ara teslimi kaçarsa Efe/Emirhan blokaj ve sonraki haftaya etkiyi aynı gün kaydeder; yeni saat eforu/kapasite uydurulmaz. Gerçek uygulama/karar/test kanıtları ilgili görev ve aynı haftalık rapora bağlanır; GCP kapatma/veri taşıma ayrı yetkilendirme bekler.

**Doğrudan main gönderim yetkisi — 6 Kasım:** Kullanıcı bu konuşmada AWS-PLAN-02 kapsamındaki dokuz plan dosyasının tek commit olarak doğrudan `main`e gönderilmesini açıkça istedi. Bu görev için PR akışı yerine normal fast-forward gönderim kullanılacak; bu talimat GitHub review kaydı veya genel ekip süreç değişikliği değildir. Uygulama/CI, gerçek AWS kaynakları ve mevcut remediation değişiklikleri kapsam dışındadır; force-push veya koruma bypass'ı yapılmaz. Doğrudan sohbet permalink'i yoktur; kaynak commit bu tarihli talimatı ve belge kontrol kanıtını taşır.

### AWS-DOC-01 — AWS'ye geçiş kararı ve açık servis seçimleri — 6 Kasım 2026

**Kaynak:** Kullanıcı bu görev konuşmasında acil GCP → AWS geçişini istedi; servis seçiminin açık kalmasını ve yönetim ile teknik belgelerin birlikte güncellenmesini seçti, ardından planın uygulanmasını istedi. Doğrudan sohbet permalink'i yoktur. Bu beyan sağlayıcı yönünü belirler; ekip review'u veya belirli AWS servislerinin onayı değildir.

**İlk karar:** AWS hedef sağlayıcıdır. 18 Ekim Cloud Run ve W2-D03 GCS seçimleri gelecekteki dağıtım planlaması için önceki bazdır; tarihsel karar/kanıtları korunur. İlk AWS-DOC-01 kaydı servisleri, hesap/bölgeyi, bütçeyi ve ağı açık bırakmıştı. Güncel staging kapsamı aşağıdaki tarihli kayıttadır. MongoDB Atlas, AI/email kararları ve ürün kapsamı korunur.

**Sahiplik:** Efe koordinasyon/API/veri/takvim; Emirhan servis, IAM/OIDC, ağ ve maliyet önerisi; Barkın frontend entegrasyonu; Kaan PDF/AI toparlanması; Umut sentetik kabul senaryoları. Gerekli incelemeler kaydedilmeden öneriler ortak onay sayılmaz.

**Bağımlılıklar:** W4-06 / [Issue #26](https://github.com/bufubro-1/HireTrack/issues/26), DEP-01, R-01/R-02/R-06 ve W2-D02/D03 açık kalır. Aşağıdaki eski kuyruk satırlarındaki GCS/Secret Manager ifadeleri mevcut sözleşme veya önceki sağlayıcı bağımlılığıdır; AWS eşdeğeri uygulanmış sayılmaz. OpenAPI hâlâ GCS başlığı/generation kullanır; sözleşme uyarlaması ayrı API/güvenlik incelemesi ve test ister.

**AWS-DOC-01 kapsamı ve kabulü (ilk belge güncellemesi):** Bu iş yalnız belgeleri güncelledi; kod, CI, cloud/GitHub ayarları, veriler ve remediation kutularını değiştirmedi, dağıtım çalıştırmadı. AWS erişim/dağıtımı o kontrolde **UNVERIFIED** idi; bu kayıt canlı kabul değildir. Uygulama takvimi artık yukarıdaki AWS-PLAN-02 ve güncel proje planındadır; gerçek kurulum/test kanıtı ayrıca beklenir. Canlı kabul için aynı commit'in API/frontend dağıtımı, `ok/connected` sağlık, negatif yetki/upload, kesinti toparlanması, sanitizasyon ve geri dönüş kanıtı gerekir. Veri taşıma ve GCP kapatma ayrıca yetkilendirilir. Review kanıtı bu kayda, yetki verildiğinde ilgili Issue/Project'e ve sahiplerin güncel haftalık raporuna bağlanır.

**6 Kasım 2026 — staging kararı:** CLI, `HireTrack` projesini, `eu-north-1` profil bölgesini ve aktif Free planı doğruladı. İlk sentetik staging için Lambda/API Gateway HTTP API/ECR, CloudFront/özel S3, Secrets Manager ve CloudWatch Logs seçildi. İlk dağıtım manuel CLI üzerinden planlanır; canlı upload ve Atlas bağlantısı ayrı kabul adımlarına bağlıdır. [Seçimler ve kalan kapılar](architecture/AWS_TRANSITION.md#synthetic-staging-decisions--6-november-2026) ilgili sahiplerin incelemesine açılır. W4-06 / #26, DEP-01 ve upload/saklama kararları uygulama ve kabul kanıtı gelene kadar açık kalır.

**6 Kasım 2026 — GCS kopyalama kararı:** [Salt okunur envanter](architecture/AWS_TRANSITION.md#gcs-inventory-and-copy-decision--6-november-2026) staging bucket'ında canlı, eski sürüm veya soft-delete nesnesi bulmadı. Bu anlık envanter için GCS → S3 nesne kopyalama adımı atlanır. Yeni yükleme ihtimali varsa cutover öncesi kontrol tekrarlanır. GCP kaynağının kapatılması veya silinmesi ve R-02 saklama politikası bu kararla kapanmaz.

### 4. hafta PR entegrasyon kararı — 6 Kasım 2026

Kullanıcı bu görev konuşmasında #34, #35, #36, #48, #49, #50 ve #51'in
mevcut PR kayıtları ve yazar geçmişi korunarak sıralı merge commit'leriyle
`main`e alınmasını onayladı. Yalnız bu yedi PR için bağımsız insan review
koşuluna açık muafiyet verdi. Bu beyan GitHub review'u veya ürün kabulü
değildir; ilgili testler, güncel PR head kontrolleri ve GitHub koruma
kuralları geçerlidir. Force-push, rebase, dal silme ve koruma bypass'ı
onaylanmadı. Sohbet için doğrudan permalink mevcut değildir.

Onaylanan sıra: **#48 → #34 → #50 → #35 → #49 → #51 → #36**.
#49'un genişletilmiş backend davranışları ile #35'in CI/BDD/entegrasyon
katkıları korunacak; nihai canlı ilan arayüzü #51'in ayrı bileşeni olacaktır.
#50, #34'ün audit düzeltmesini zaten içerir; iki PR'ın katkısı korunur.

Kullanıcı ayrıca staging dağıtımının manuel kalmasını açıkça onayladı.
`deploy-staging.yml` yalnız `workflow_dispatch` ile çalışır; OIDC, IAM ve
ortam kontrolleri değiştirilmez. Bu görev dağıtım başlatmaz. İlk yönetici,
giriş hız sınırlaması, #46/#47, staging ve ürün kabulü açık kalır.
Issue/Project kapatma veya remediation kutucuklarını işaretleme yetkisi
verilmedi; mevcut tarihsel test raporları yeni sonuçlar gibi sunulmaz.

### Phase 0 çalışma anlaşması önerileri — 28 Ekim 2026

Bu maddeler öneridir; mevcut katkı ve haftalık dal kuralları geçerliliğini korur. Kanıt ve dal tablosu: [Phase 0 envanteri](reports/efe/PHASE_0_BASELINE_2026-10-28.md).

| ID / etki | Soru ve öneri | Sahip / gerekli onay | Hedef | Durum |
|---|---|---|---|---|
| HT-003-A / HT-002, HT-012, HT-020 | Kişisel haftalık dallarla devam mı, güncel main'den kısa ömürlü görev dalları mı? Öneri: eski işleri koruyarak küçük görev PR'ları; geçiş ayrıntıları ve dalların geleceği sahiplerce belirlenir. | Efe; altı üyenin katılımı | 1 Kasım kontrolü | Açık; onay yok |
| HT-003-B / HT-011, HT-014 | Review sayısı, gerekli CI kontrolleri ve acil istisna yetkisi/kanıtı ne olacak? Öneri: bağımsız insan review'u ve ilgili geçen kontroller; istisna ve bypass koşulları ayrıca kararlaştırılır. | Efe + Emirhan; ekip ve QA incelemesi | 1 Kasım kontrolü | Açık; canlı kurallar doğrulanmadı |
| HT-003-C / HT-001, HT-003 | GitHub/cloud yöneticileri kimler ve her üyenin teknik ve yönetim görevi ne? Öneri: mevcut teknik sahiplik korunsun, yönetim görevleri ekipçe atansın. | Efe + Emirhan; altı üye | 1 Kasım kontrolü | Açık; yönetim görevleri teyit edilmedi |

### W3-K01 audit sınırı inceleme önerisi — 31 Ekim 2026

**Karar sorusu:** Kaan, AI audit olayında hangi alanlar bulunabilir ve
`anomaly` açıklaması ile diğer serbest metin alanlarının kişisel veri veya ham
sağlayıcı içeriği taşımaması nasıl güvenceye alınacak?

**Etkilenen iş:** W3-K01, W4-04 / [issue #27](https://github.com/bufubro-1/HireTrack/issues/27), HT-010 ve FR-18.
**Karar sahibi:** Kaan. **Gerekli incelemeler:** Efe (API/veri), Emirhan
(güvenlik), Umut (sentetik testler). **Hedef:** 1 Kasım W4-04 kontrolü.
**Durum:** Açık; kullanıcı 31 Ekim'de henüz bir karar olmadığını bildirdi.
Kaan'ın kararı ve inceleme kanıtları bekleniyor; nihai karar kaydedilmedi.

Mevcut `build_ai_audit_event`, serbest `anomaly` metnini doğrudan çıktı
sözlüğüne kopyalar. Örneğin sentetik bir sağlayıcı hatası e-posta veya CV
alıntısı içeriyorsa, çağıran taraf bunu audit depolama ya da loga aktardığında
veri minimizasyonu ihlal edilebilir. Bu olası akışın üretimde bağlı olduğu
doğrulanmadı; kaynak aramasında builder çağrıları yalnız testlerde görüldü.
`action`, kimlik, sürüm ve referans alanları da serbest dizgedir; yalnız
`anomaly` alanını kapatmak tüm alanların güvenli olduğunu kanıtlamaz.

**Öneri, onay değil:** Serbest anomali açıklamasını kaldırmak veya güvenli,
önceden tanımlı koddan üretmek; diğer metin alanlarının kaynak ve doğrulama
sınırını ayrıca belirlemek. Kaan karar sahibi; Efe veri/API, Emirhan güvenlik,
Umut sentetik negatif testler için inceler. Saklama süresi R-02 kapsamında
açıktır. Bu öneri ekip onayı değildir; W3-K01 açık kalır.

**1 Kasım 2026 — Kaan kararı:** Kaan, Efe'nin `fix/27-ai-audit-boundary`
(`1668065`) düzeltme yaklaşımını **kabul etti**: serbest `anomaly` metni
reddedilir, servis olaylarında yalnız `anomaly_code` kullanılır; `action` yalnız
`AiAuditAction` servis listesinden gelir. Kaan'ın yönergesiyle sınır, kalan
serbest string alanlara genişletildi: `entity_id`, `input_reference`,
`output_reference` ve sürüm alanları yalnız boşluksuz, token benzeri karakterlerle
(uzunluk sınırlı) kabul edilir; reddedilen değer hata metninde tekrarlanmaz.
Bu desenler cümle, e-posta ve yapıştırılmış CV metnini engeller, ancak tek bir
düz kelimeyi engelleyemez; kimlik ve sürüm değerlerini yalnız sistemin üretmesi
çağıranın sorumluluğunda kalır. Bu **Kaan'ın sahip kararıdır**; Efe API/veri,
Emirhan güvenlik ve Umut test incelemeleri ile insan PR review'u hâlâ
gereklidir. Uygulama `feature/27-ai-job-record` dalındadır (henüz push/PR yok).

**31 Ekim uygulama notu:** Kullanıcı düzeltme istediği için audit builder'da
serbest `anomaly` metni güvenli hata ile reddedildi; `anomaly_code` korunur.
Bu davranış değişikliği önceden serbest metin gönderen çağrıları reddeder;
depo içi kaynak taramasında böyle bir çağrı bulunmadı. Sentetik negatif testler
eklendi. Diğer serbest kimlik/sürüm/referans alanlarının sınırları, Kaan'ın
kararı ve insan incelemesi hâlâ açıktır; bu not ekip onayı değildir.

**31 Ekim ek sertleştirme:** Builder yalnız OpenAPI `AiAuditAction` listesindeki
servis olaylarını kabul eder; maskelenen değer sayıları negatif olmayan tam
sayılarla sınırlandırılır. Desteklenmeyen maske anahtarı hata metninde
tekrarlanmaz. Bu değişiklik serbest referans/sürüm alanlarının veya gerçek
saklama/log zincirinin güvenli olduğunu göstermez; insan review'u bekler.

### PR #22 ve #23 review kanıtı — 31 Ekim 2026

GitHub API yeniden kontrolünde [PR #22](https://github.com/bufubro-1/HireTrack/pull/22)
kapalı ve birleşmiş, hedefi `main`; [PR #23](https://github.com/bufubro-1/HireTrack/pull/23)
kapalı ve birleşmiş, hedefi `docs/weekly-pm-control` olarak döndü. Her iki PR'ın
review listesi boş döndü. Bu sonuç, var olabilecek diğer sohbetleri veya
incelemeleri kapsamayan GitHub review kaydıdır. PR #23 için önceki PM istisnası
mevcut tarihsel kayıtta korunur; PR #22 için kullanıcı talimatıyla yapılan
teslim geçmişi aşağıdaki satırda korunur. Yeni review veya onay iddia edilmez.

### HT-021 salt okunur akış — 31 Ekim 2026

Kullanıcının devam talimatıyla recruiter/administrator için mevcut sözleşmedeki
ilan listesini kullanan yerel bir başlangıç hazırlandı. JWT HS256 ve 15 dakika,
aktif kullanıcı kontrolü, 32 bayt asgari anahtar ve MongoDB `internal_users` /
`job_requisitions` koleksiyonları bu ilk uygulamanın teknik seçimleridir;
ekip kararı veya review olarak kaydedilmez. Bcrypt 72 bayt sınırı, 128
karakterlik login sözleşmesiyle uyum, oturum iptali, login hız sınırı, hesap
sağlama ve gerçek veri ile çalışma kapıları Efe/Emirhan/Umut incelemesine
açıktır. Bu akış yönetici–başvuru kaynak kapsamı W2-D01 kararını çözmez;
başvuru veya insan işe alım geçişlerini uygulamaz.

**31 Ekim devamı:** Kullanıcı kapsamı tamamlama talimatıyla aynı akışa ilan
taslağı oluşturma, doğrulanmış taslağı yayınlama ve yalnız yayınlanan ilanları
listeleme eklendi. Oluşturma/yayınlama audit metadatası ilan belgesine atomik
olarak gömülür; `audit_records` koleksiyonu ve genel audit API'sine aktarım
henüz yoktur, Efe/Emirhan incelemesi bekler. Eski
`tests/requirements/test_uc01_requisitions.py` düz `required_qualifications`
alanı ve sentetik sabit bearer token kullanırken OpenAPI
`qualifications.required` ve gerçek JWT tanımlar; test bu uyumsuzluk
gizlenmeden başarısız kalır. Sözleşme ve kabul testi uyumu Efe/Umut incelemesine
açıktır; bu uygulama ortak onay veya tamamlanmış review değildir.

| ID | Karar / yapılacak iş | Mevcut öneri veya açık seçenek | Sorumlu ve gerekli katılım | Hedef | Durum ve kaynak |
|---|---|---|---|---|---|
| W2-D01 / W2-R08 | İnsan geçişleri, ilgili hiring manager'ın ilan/başvuru kapsamı ve atama API sınırı birlikte kararlaştırılacak; AI `Offer` veya `Rejected` başlatamaz. | Oğuzhan'ın altı ileri geçiş önerisi kayıtlı; manager kapsamı ve ortak API kabulü açık. | Efe + Oğuzhan; Umut yetki/ret testlerini inceler. | 3. hafta kontrolü, 25 Ekim | **Açık;** ortak kabul ve kaynak kapsamı kanıtı yok. [Efe'nin açık iş kaydı](reports/efe/WEEK_03_REPORT.md), [workflow kaydı](reports/oguzhan/WEEK_02_WORKFLOW.md). |
| W2-D01 / W2-R08 — 1 Kasım ek kayıt | Hiring manager okuma kapsamı ve aday eşleştirme | Efe bu konuşmada manager'ın kuruluşundaki tüm ilanları ve başvuruları görmesini ve anahtar kelimelerle aday eşleştirmesini istedi. Geçiş yetkisi ve eşleştirme ayrıntıları kararlaştırılmadı. | Efe + Oğuzhan; Umut test incelemesi. | Ortak API kabulünden önce | **Kısmi;** Oğuzhan/QA incelemesi ve kuruluş sınırının teknik temsili açık. UC-04 ilgili başvuru kapsamını şart koşar; etkisi ortak incelemeye sunulmalıdır. |
| W2-D01 / W2-R08 — tek kuruluş | İlk sürümde kuruluş kapsamı | Efe bu konuşmada kuruluş sınırının bir olarak kalmasını istedi; mevcut kurulum tek kuruluş kabul edilir. Hiring manager tüm ilanları ve başvuruları okuyabilir; bu karar yazma veya durum geçişi yetkisi vermez. | Efe; Oğuzhan workflow ve Umut QA incelemesi. | Ortak API kabulünden önce | **Ürün kararı kaydedildi;** başvuru okuma uygulaması ve ekip incelemesi açık. Çok kuruluş desteği gerekecekse ayrı tasarım ve güvenlik incelemesi gerekir. |
| W4-01 kullanıcı tekilliği ve ilk yönetici | Normalize e-posta için unique index'in dağıtımda hazırlanması ve ilk yöneticinin güvenli sağlanması | Yerel taslak kullanıcı oluştururken `uq_internal_users_email` indeksini doğrular/oluşturur; var olan yinelenen veri veya eksik indeks yetkisi işlemi engeller. Üretim bootstrap yöntemi belirlenmedi. | Efe + Emirhan; Umut test incelemesi. | Staging öncesi | **Açık;** indeks hazırlama yetkisi, mevcut veri kontrolü ve ilk yönetici sağlama yöntemi ekipçe kararlaştırılmalı; sırlar kayda yazılmaz. |

Takip: [Hiring Manager kapsamı ve eşleştirme #46](https://github.com/bufubro-1/HireTrack/issues/46), [ilk yönetici ve e-posta indeksi #47](https://github.com/bufubro-1/HireTrack/issues/47). Bu issue'lar ekip kabulü anlamına gelmez.
| W3-O01 / W2-D01 | Altı insan geçişi, 19 ret çifti ve geçişin audit/bildirim yan etkisi API kabulüne bağlanacak. | Oğuzhan'ın 25 çiftlik matrisi ve yedi sentetik kabul örneği [3. hafta raporunda](reports/oguzhan/WEEK_03_REPORT.md) inceleme önerisidir; çalışan transition endpointi yok. | Efe ürün/API ve manager kaynak ilişkisi; Oğuzhan workflow; Umut QA. | 3. hafta kontrolü, 25 Ekim | **Açık;** Efe/QA onayı, OpenAPI hizalaması ve API-level test kanıtı bekleniyor. |
| W2-O02 / W2-O-D07 | Interviewer atama yetkisi, scorecard puan şeması ve düzeltme yaşam döngüsü kararlaştırılacak. | Oğuzhan yalnız recruiter ataması ve kriter başına 1–5 tam sayı + boş olmayan yazılı gerekçe tercih etti; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) kapalı ve birleşmemiş. Kriter adları/sayısı, ayrı gerekçe, düzeltme ve saklama açık. `ANALYSIS.md` manager/administrator atamasına da izin veriyor; UC-05 yalnız recruiter diyor. | Efe ortak ürün/API/veri kararı; Oğuzhan workflow; Barkın UI ve Umut test incelemesi. | 4. hafta sözleşmesinden önce | **Açık;** Oğuzhan tercihi ortak onay veya çalışan özellik değildir. [3. hafta raporu](reports/oguzhan/WEEK_03_REPORT.md). |
| W2-D04/D05 | PDF için 5 MB bayt yorumu, sayfa/karakter aşımında `uncertain` ve `422` ayrımı, audit `service_name` alanı kararlaştırılacak. | Efe'nin 5 MB = 5.000.000 bayt yorumu taslak; Kaan'ın diğer alanları incelemesi açık. | Kaan karar sahibi; Efe API/veri, Emirhan güvenlik, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** Efe'nin sözleşme taslağı Kaan/Emirhan incelemesi bekliyor. [Efe kaydı](reports/efe/WEEK_03_REPORT.md), [Kaan kararları](reports/kaan/WEEK_02_DECISIONS.md). |
| R-02 | Özgeçmiş, profil, embedding ve audit verilerinin GCS/Mongo saklama süresi ve silme akışı onaylanacak. | Bu kuyrukta onaylı süre ve silme seçenekleri henüz kayıtlı değil; veri sahipleri seçenekleri netleştirecek. | Efe + Emirhan; Kaan veri/AI alanlarını inceler. | 3. hafta kontrolü, 25 Ekim | **Açık;** onaylı süre ve silme testi yok. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| W2-D02/D03 | Upload/completion sırrının ömrü, yeniden deneme ve kötüye kullanım sınırları, GCS generation ve imzalı URL politikası kararlaştırılacak. | API taslağı mevcut; güvenlik parametreleri ve hata testleri açık. | Emirhan güvenlik incelemesi; Efe API, Kaan PDF, Umut hata testleri. | 3. hafta kontrolü, 25 Ekim | **Açık;** sözleşme taslağı ve güvenlik incelemesi ayrı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| R-04 | Bildirim sağlayıcısı, retry/outbox ve hata/tekrar davranışı kararlaştırılacak. | Oğuzhan altı izinli geçişin her birinde tek aday durum bildirim olayı tercih etti; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) birleşmedi. Sağlayıcı, retry/backoff, dedup/outbox ve teslim/saklama politikası ortak karara bağlanmadı. | Oğuzhan + Emirhan; Efe API, Umut test incelemesi. | 3. hafta kontrolü, 25 Ekim | **Açık;** [3. hafta planı](reports/weekly_plan/WEEK_03_PLAN.md), [3. hafta workflow önerisi](reports/oguzhan/WEEK_03_REPORT.md). |
| DEP-01 | Yeni Atlas kimliğinin staging Secret Manager aktarımı, ağ erişimi ve bağlı sağlık kanıtı tamamlanacak; sır bu dosyaya yazılmayacak. | Secret Manager aktarımı ve staging health doğrulaması planlı; canlı kanıt açık. | Efe + Emirhan. | 3. hafta kontrolü, 25 Ekim | **Açık;** gerçek staging `ok/connected` doğrulanmadı. [Efe kaydı](reports/efe/WEEK_03_REPORT.md). |
| W3-K01 / PR #23 | AI audit kurucusundaki serbest `anomaly` metninin ham CV/sağlayıcı yanıtı taşımasını önleyen sınır. | `anomaly` parametresi sınırsız metin kabul ediyor; güvenli sabit/şablon yaklaşımı öneridir. | Kaan düzeltme; Efe API/veri, Emirhan güvenlik, Umut test incelemesi. | W4-04 kabulü, 1 Kasım | **Kaan kararı verildi (1 Kasım), uygulama dalda; review açık.** Önceki durum: **Açık risk;** 25 Ekim ilk taramasında PR #23'te review ve PM kararı yoktu. Ardından PM bu konuşmada `80c040f` için kabul verip yalnız bu PR'ın insan review'unu atladı; [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) entegrasyona `751b456` ile alındı ve [AI CI](https://github.com/bufubro-1/HireTrack/actions/runs/40213163912) geçti. Sohbet izni GitHub review'u değildir; risk kapanmadı. [Kapanış](reports/closure/WEEK_03_CLOSURE_2026-10-25.md), [W4-04](reports/backlog/WEEK_04_BACKLOG.md). |

## Öncelikli PR incelemesi ve erişim işi

| İş | İlgili üyeler | Durum ve kapanış kanıtı |
|---|---|---|
| [PR #22](https://github.com/bufubro-1/HireTrack/pull/22) için kapsam incelemesi | Kaan: AI/PDF; Oğuzhan: workflow; Emirhan: güvenlik/CI/Project; Umut: testler. | 21 Ekim'de kullanıcı talimatıyla `efe_feat` (`05910bf`) yerel `main`e `7f4773a` commit'iyle birleştirilip `origin/main`e gönderildi. Reviewer ataması, insan incelemesi ve PR'ın GitHub durumu bu ortamda doğrulanmadı; bunlar GitHub PR kaydıyla ayrıca takip edilir. [Efe'nin raporu](reports/efe/WEEK_03_REPORT.md). |
| Altı üyenin GitHub hesapları ve reviewer erişimini doğrulama | Efe ve GitHub Project yöneticisi Emirhan. | [Charter](CMPE331/CHARTER.md) hesap eşleşmesini README'de istemektedir. Bu depoda doğrulanmış eşleşme yok; özel depo erişimiyle doğrulanıp [kök README](../README.md) güncellenecek. |
| 3. hafta kişisel raporları | Altı üye kendi kayıtlarının sahibidir. | 25 Ekim'de Efe, Oğuzhan ve Barkın'ın `WEEK_03_REPORT.md` dosyaları `main`dedir; Kaan'ınki önce PR #23 dalındaydı, sonra `751b456` ile entegrasyona alındı ve main'i bekliyor. Umut'un [konu bazlı QA raporu](reports/umut/WeekThreeQAReport.md) vardır. Emirhan'ın 3. hafta kişisel raporu görünmedi. Eksik rapor ve Project kanıtı [kapanışta](reports/closure/WEEK_03_CLOSURE_2026-10-25.md) açık tutulur; başkası adına başarı yazılmaz. |


## UC06-SCOPE-01 — Existing recruiter read direction — 16 November 2026

**Tracking:** #105 / PR #123; #86 / PR #138; UC-06, FR-11/16, NFR-04.
**Status:** Existing SDD-D01 product direction retained; QA alignment and
independent human review pending. Efe requested this reviewable clarification
on 16 November; publication is not Umut's approval or implemented coverage.

Retain organization-wide recruiter/hiring-manager reads for the single-organization
release, assignment-scoped interviewer reads and audited administrative reads.
Hiring-manager transition authority remains limited to explicitly assigned jobs.
This agrees with the current OpenAPI, `applications.staff_scope` and design report;
it grants no new permission and adds no recruiter job-assignment mechanism.

The older BDD job-limited-recruiter precondition must be explicitly aligned with
that direction. The [UC-06 QA guidance](requirements/UC06_SCOPE_GUIDANCE.md)
defines the requested positive recruiter checks, separate real-resource denial
checks, retained filter/pagination assertions, owner responsibilities and fresh
verification evidence. Umut must reconcile PR #123's unmerged 13 November OPEN
proposal and retain historical counts and existing change requests. Do not
silently substitute an interviewer, skip the old expectation or infer acceptance.

No application/test/API/dependency/CI changes or runtime checks are part of this
record. #105 and the separate #90/#89/#106 acceptance gates remain open.


## GitHub Flow — reported team agreement

The user reports that the team has approved GitHub Flow as its development strategy. Record the decision date, participating owners, agreement evidence, and any remaining naming or release details when available. This agreement does not authorize migration or deletion of existing branches, or establish that repository rules are active.

## DEL-09-02 — UC06 recruiter read scope (13 November 2026)

**16 November 2026 QA disposition:** The OPEN proposal below is historical.
Existing SDD-D01 selects organization-wide recruiter reads;
[PR #150](https://github.com/bufubro-1/HireTrack/pull/150) records UC06-SCOPE-01
and requests explicit QA alignment. At Umut's instruction, the local #123
correction replaces the obsolete recruiter allowlist scenario with cross-job
recruiter reads and separately named interviewer resource denials.
See [fresh checks and review limits](reports/umut/UC06_QA_ALIGNMENT_2026-11-16.md).
QA correction is committed as `e40875b`; independent human review of #150 and
#123 remains pending. No new permission model or human approval is inferred.

**Status:** OPEN proposal; no new permission model or human approval recorded.<br/>
**Decision owners:** Efe (product/API, #86), Umut (acceptance evidence).

The committed `application_filters.feature` scenario requires a recruiter limited
to selected jobs. `docs/REQUIREMENTS.md` section 7 permits recruiter application
reads without defining a job allowlist, and `applications.staff_scope` currently
returns organization-wide reads for recruiters. The single-organization decision
does not define a recruiter job-ownership mechanism. These sources must be aligned
before the BDD precondition can be implemented meaningfully.

Options: (1) confirm organization-wide recruiter reads and explicitly revise this
scenario to test an approved resource-limited role; or (2) approve a recruiter
job-assignment contract, persistence representation and enforcement, then test that
scope before filtering/pagination. Neither option is selected by the QA change.
Do not substitute an interviewer or an empty result fixture silently.

Evidence: [#105 coverage report](reports/umut/DEL0902_ACCEPTANCE_COVERAGE.md),
baseline `a6dc0c6365a09fb2736b0ecafc69196f4d704331`; three undefined scope steps
remain visible in full Behave. Related implementation: [#86](https://github.com/bufubro-1/HireTrack/issues/86).

## DEPLOY-GAP-01 — Temporary staging deployment gap after GCP workflow removal — 18 November 2026

**Tracking:** PR #175 (review by Efe, 18 November 2026, P2); NFR-09; draft PR #161.
**Status:** APPROVED for PR #175. Emirhan approved on 18 November 2026
(recorded at his request by Claude Code). Efe Emin Uzundemir (PM) approved on
18 November 2026 in a [PR #175 comment](https://github.com/bufubro-1/HireTrack/pull/175#issuecomment-6977689926).
NFR-09 remains open until a successful GitHub Actions staging or demo deployment
is verified.

PR #175 removes `.firebaserc`, `firebase.json` and the manual GCP
`deploy-staging.yml` workflow because HireTrack no longer deploys to Google
Cloud. After the merge, `ci.yml` is the only GitHub Actions workflow on `main`,
so NFR-09 (staging/demo deployment through GitHub Actions) is temporarily
unmet. Draft PR #161 adds EC2 Compose files and a runbook but no deployment
workflow.

Proposed handling:

- The gap lasts until a reviewed AWS deployment workflow is merged into `main`.
  Replacement owner: Emirhan. Target merge date: 25 November 2026. A missed
  date must be recorded here with a new date and reason.
- No staging or demo deployment may be claimed through GitHub Actions while the
  gap is open. Any manual demo deployment must be recorded as manual evidence.
- Rollback path: revert PR #175, or restore the workflow from
  `61b1a27689e12109374e1534d6d1969d09278d00`
  (`git show 61b1a27:.github/workflows/deploy-staging.yml`). Restoring the file
  does not prove that the GCP project, Workload Identity Federation or service
  accounts still exist; their state is UNVERIFIED.

This record changes no application code, CI workflow or cloud resource.
