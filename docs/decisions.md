# HireTrack — shared decision and review queue

**Last local scan:** 25 October 2026<br/>
**Status:** The items below are recorded as open in the source documents. This list
does not imply that any proposal has been jointly approved or that a PR reviewer has
been assigned on GitHub.

Shared decisions and pending human reviews are addressed before implementation work
that depends on them. The PM clarifies priority and target dates during the weekly
check. An item is closed only when a dated decision/review link, an affected contract
or test update, and approval from the relevant owners are recorded.

## DEL-03-04 (#100) Phase B — Semantic matching worker budget, key isolation, and Atlas index governance — 26 November 2026

**Status** — Dated addendum for [DEL-03-04 (#100)](https://github.com/bufubro-1/HireTrack/issues/100) Phase B semantic matching, addressing `@Emoli22`'s PR #186 review conditions (`#6005342125`). All historical decision records below remain preserved unchanged. Live Atlas index creation, live runtime grants, and live `$vectorSearch` execution remain **`NOT RUN` / `UNVERIFIED`** until separately authorized.

**Tracking** — [#100](https://github.com/bufubro-1/HireTrack/issues/100), [#99](https://github.com/bufubro-1/HireTrack/issues/99), [#142](https://github.com/bufubro-1/HireTrack/issues/142), [#144](https://github.com/bufubro-1/HireTrack/issues/144), [#146](https://github.com/bufubro-1/HireTrack/issues/146), [PR #186](https://github.com/bufubro-1/HireTrack/pull/186).

- **Worker attempt policy and MongoDB operation budget:** `INITIAL_MVP_POLICY.max_lease_seconds` in `backend/app/worker_policy.py` is raised from `1020` to `1050` seconds (+30 s) and `ATTEMPT_MONGO_OPERATIONS` in `backend/app/worker_mongo.py` is raised from `11` to `12` to cover the fenced `ai_embeddings.insert_one` write (`12 × 15 s = 180 s < 210 s` cumulative slack after the 840 s three-stage provider budget).
- **Worker-side job embedding generation (`GEMINI_API_KEY` isolation):** Requisition qualification embeddings are generated worker-side (`sync_one_job_embedding` in `backend/app/assessment_worker.py`) and persisted to `ai_job_embeddings` rather than issuing Gemini embedding calls from the API process. This preserves `#99`/`#142`/`#144` isolation keeping `GEMINI_API_KEY` confined to `/run/hiretrack/worker.env`.
- **Atlas Vector Search index specification and setup-vs-runtime privilege separation:** The index definition (`ix_ai_embeddings_vector`, `atlas-vec-v1`, 768-d `cosine`, with `job_id`, `application_id`, and all five version-pin fields as `filter` pre-filter fields) is version-controlled in [`infra/atlas/ai_embeddings_vector_index.json`](../infra/atlas/ai_embeddings_vector_index.json), and separate time-limited setup vs. scoped runtime collection privileges are specified in [`docs/operations/ATLAS_VECTOR_INDEX_RUNBOOK.md`](operations/ATLAS_VECTOR_INDEX_RUNBOOK.md). Live Atlas execution remains `NOT RUN` / `UNVERIFIED`.

## DEL-03-02-D01 / #99 Addendum — Worker provider timeout, attempt ceiling, and embedder wiring — 26 November 2026

**Status** — Dated addendum recorded at PM Efe Emin Uzundemir's (`@bufubro-1`) direction in response to [PR #258](https://github.com/bufubro-1/HireTrack/pull/258) review (`@Emoli22`). The historical 14 November DEL-03-02-D01 and #99 provider-transport records below remain preserved unchanged. Independent re-review of PR #258 remains required.

**Tracking** — [#99](https://github.com/bufubro-1/HireTrack/issues/99), [#142](https://github.com/bufubro-1/HireTrack/issues/142), [#75](https://github.com/bufubro-1/HireTrack/issues/75), DEL-03-02-D01, [PR #258](https://github.com/bufubro-1/HireTrack/pull/258) (`UC-03`, `FR-06`–`08`/`18`, `NFR-05`/`06`).

- **Live smoke evidence (#99):** Synthetic live Gemini runs showed `gemini-3.6-flash` generation calls taking **48.7–68.2 s** (run #1 timed out twice at 45 s; run #2 completed in 68.15 s; run #4 EN profile extraction took 48.706 s), exceeding the prior 45-second per-call bound. Live `GeminiProvider.embed` (`gemini-embedding-001`, 768-d) also succeeded on both synthetic Turkish and English resumes (~0.35 s in runs #3 and #4).
- **Updated initial MVP worker policy (`INITIAL_MVP_POLICY`):**
  - `provider_timeout_seconds`: **90.0 seconds** (updated from 45.0 s).
  - `lease_seconds`: **315 seconds** (updated from 180 s). Single-stage worst-case call and backoff budget is `3 × 90 + 2 + 8 = 280 s`, preserving the `35.0 s` per-stage slack for the `15.0 s` MongoDB operation deadline (`INITIAL_WORKER_MONGO_TIMEOUTS`).
  - `max_lease_seconds`: **1020 seconds** (updated from 600 s). With `provider.embed` wired as the optional third provider stage (`EMBEDDING_FAILED` is retryable in `TRANSIENT_CODES`), the three-stage worst-case provider budget is `3 × 280 = 840 s`. A `1020 s` ceiling leaves `180.0 s` of cumulative slack for S3 read, PDF extraction/masking, requisition lookup, four stage lease renewals, assessment storage, and fenced publication (enforced in `MongoTimeouts.check_against` against the 11 required database operations — `4 × 2` renewal ops + requisition read + insert + fenced update = `165.0 s` minimum; the 3-op non-matching renewal fallback and S3/extraction time remain outside that check).
  - `max_attempts`: **3 total worker attempts** (unchanged).
- **Operational impact and preserved gates:**
  - Raising `lease_seconds` to `315 s` extends the crash-reclaim window from `180 s` to up to `315 s` for an abruptly crashed or SIGTERM-terminated attempt. `compose.staging.yaml` `stop_grace_period: 60s` remains shorter than one stage and is tracked as a non-blocking follow-up for `#144` / runbook documentation rather than changed here.
  - Wiring `provider.embed` in `app.worker.run_loop` executes optional stage 4 (`EMBEDDING`, non-fatal on failure) on the masked-text `CandidateProfile` and records `embedding_model_version` and `ai.embedding.*` audit metadata; raw embedding vectors remain excluded from `ai_assessments` persistence (`PipelineResult.to_persistence`).
  - `WORKER_ENABLED` remains `false` by default in code and `compose.staging.yaml`. Emirhan's operational clock-source, clock-skew, and runtime confirmation under `#75` (DEL-03-02-D01 condition 4) and separate PM enablement authorization still apply before setting `WORKER_ENABLED=true`.

## COURSE-DEADLINE-01 — Software Testing Report postponed to 29 November 2026 — 19 November 2026

**Status** — Schedule update recorded at PM Efe Emin Uzundemir's (`@bufubro-1`) direction.

**Tracking** — [#76](https://github.com/bufubro-1/HireTrack/issues/76), [#78](https://github.com/bufubro-1/HireTrack/issues/78).

- The course Software Testing Report deadline is updated from **22 November 2026 23:59** to **29 November 2026 23:59** (Europe/Istanbul).
- Active schedule and planning references ([syllabus](CMPE331/syllabus.md), [charter](CMPE331/CHARTER.md), [Gantt chart](CMPE331/gantt_chart.plantuml), [project plan](PROJECT_PLAN.md), [personnel plan](PERSONEL_PLAN.md), [Week 7 plan](reports/weekly_plan/WEEK_07_PLAN.md), [Week 7 backlog](reports/backlog/WEEK_07_BACKLOG.md), and the [16 November delivery checklist](../HireTrack_DELIVERY_TODO_2026-11-16.md)) reflect the revised 29 November deadline.
- Historical dated snapshots (including prior TA contribution reports, 6 November AWS transition/WBS entries, and the remediation audit baseline) remain preserved unchanged. Other course deadlines (24 November Peer Scoring 2, 30 November Codebase submission) are unchanged.
- **Process alignment and direct-to-`main` exception (19 November 2026):** `AGENTS.md` was updated alongside this deadline change to codify single-independent-approval, security/integrity-first review triage (blocking regardless of P2 label while deferring cosmetic/edge-case P2/P3 as follow-ups), decoupled base-staging vs worker/audit/SES rollouts, concise Issue decisions for low-risk reversible choices, and daily 15-minute PR clearing. Because the revised deadline and workflow rules immediately affect all active PRs, PM Efe Emin Uzundemir (`@bufubro-1`) explicitly authorized a Section 5 / F03 exception to commit and push these 11 documentation files directly to `main` without waiting for pre-merge independent review, while preserving the unrelated working-tree edit in `.github/pull_request_template.md`. Independent team visibility and follow-up review remain open.

## AWS-SHARED-05 — Delivery handoff update — 24 November 2026

**Tracking:** [#146](https://github.com/bufubro-1/HireTrack/issues/146);
UC-03, FR-18, NFR-04–06; DEL-03-02-D01 condition 7.

This dated update preserves the 18 November record below. Its pending
re-review status describes that revision, rather than the current decision:
[PR #170](https://github.com/bufubro-1/HireTrack/pull/170) merged as
`66e97dd76f991cbb3724e313dcda1361d32c65a7`, after Umut
[approved the final decision revision](https://github.com/bufubro-1/HireTrack/pull/170#pullrequestreview-5955823931).
Emirhan's earlier direction approval and Kaan's inventory response are
linked in the [delivery handoff](operations/CLEANUP_DELIVERY_HANDOFF.md).
The selected direction remains operator-controlled maintenance for synthetic
data, with verified writer settlement, retained-reference protection and a
separately approved manifest. No retention period is added.

The subsequent inputs are merged: API quiescence
[#192](https://github.com/bufubro-1/HireTrack/pull/192), operating-procedure
proposal [#196](https://github.com/bufubro-1/HireTrack/pull/196), and read-only
inventory [#187](https://github.com/bufubro-1/HireTrack/pull/187). A merge is
not execution acceptance. The GitHub review scan found no approval on
#196's final head `ed5bd1c62a02a34fa9375388a7d414fd808fe434`; independent
review of the procedure remains a follow-up gate. Current assessment
protection covers `resume.assessment_id`, `ai_history[].assessment_id` and
`ai_last_result.assessment_id` across all applications, with fail-closed
handling of unreadable references. The older one-pointer description below
is historical; the current procedure must preserve all three fields.

[#98's closure](https://github.com/bufubro-1/HireTrack/issues/98#issuecomment-7112473368)
accepts its worker-integration scope only. Runtime wiring and enablement
remain separate under [#142](https://github.com/bufubro-1/HireTrack/issues/142)
and this cleanup handoff. They remain pending explicit PM authorization and
the required evidence; this update does not enable the worker.

The [delivery handoff](operations/CLEANUP_DELIVERY_HANDOFF.md) defines
separate [CLN-01 #229](https://github.com/bufubro-1/HireTrack/issues/229)
(operational gates/access), [CLN-02 #230](https://github.com/bufubro-1/HireTrack/issues/230)
(cleanup implementation) and [CLN-03 #231](https://github.com/bufubro-1/HireTrack/issues/231)
(independent verification) tasks, owners, dependencies and acceptance
evidence. The PM authorized their creation and handoff publication on
24 November. The PR and #146/#98 comments will carry the publication links;
owner acknowledgment and current-week owner-report backlinks remain pending. The
[PM Week 8 report](reports/efe/WEEK_08_REPORT.md) records this preparation.
No IAM/Atlas change, cleanup execution, automatic expiry or real-candidate
policy is authorized. S3 accepted-PUT settlement and live Atlas observer
capability remain unverified.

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

## Open shared decisions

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

### AWS-TEAM-01 — Shared AWS integration decisions — 6 November 2026

**Status: Proposed / awaiting input from relevant owners.** The user requested that
the shared decisions in Emirhan's [PR #54](https://github.com/bufubro-1/HireTrack/pull/54)
preparation be addressed with the other team members through a separate PR.
This record opens the questions and proposals for review; it does not grant a
technical selection, test exception, deployment, or team approval. Historical
decisions and individual ownership are preserved.

**Review baseline:** PR #54 head `f03f0148fd44478b8e47440b5d46817d2bf3c9b4`;
current `main` planning baseline `37462eca5b7ab635210ee8a681a473c7ff4fbcd6`.
The [PR #54 report](https://github.com/bufubro-1/HireTrack/blob/f03f0148fd44478b8e47440b5d46817d2bf3c9b4/docs/architecture/AWS_TRANSITION.md#L28)
records `eu-north-1`, Lambda/HTTP API/ECR, CloudFront/private S3, and the initial
synthetic staging design; these are proposal/decision statements in the PR, not joint
acceptance or evidence of provisioned resources. The initial phase includes a single
IAM-protected health route and a mock frontend; Atlas and OIDC are deferred. The
[AWS-01 plan](PROJECT_PLAN.md), however, requires IAM/OIDC and Atlas `ok/connected`
acceptance. This scope difference will be explicitly resolved through
AWS-SHARED-01/02/08 below; smoke success will not count as full acceptance.

#### Decision table

The current status of all rows is **Proposed / awaiting approval**. The single tracking
owner collects input and does not approve on behalf of the shared decision owners.
Numeric limits are decided only by the relevant owner with rationale; fabricated default
values are not assigned to open fields.

| ID / reference | Decision question and current status | Option / review proposal (not approval) | Single tracking owner; required decision/review owners | Target / gate | Acceptance and response evidence |
|---|---|---|---|---|---|
| **AWS-SHARED-01** / AWS-01, W4-06, #26, [#53](https://github.com/bufubro-1/HireTrack/pull/53) | What is the gate for the initial synthetic deployment while eight existing 404 test failures remain? PR #54 keeps the full backend test gate open. | Options: hold deployment until all gates pass, or record an explicitly scoped narrow exception solely for the IAM-health/mock smoke test. Proposal: a smoke exception requires an Efe/Umut decision; full AWS-01/product acceptance and primary test expectations are preserved. | **Efe**; Umut QA and Emirhan deploy review. An exception awaits an Efe/Umut decision. | **6 November, before initial deployment** | Selected gate, rationale, exact command/commit, and actual PASS/FAIL/SKIP/PENDING; if an exception applies, its scope/duration/approval link. Merging #53 alone is neither a defect resolution nor permission to deploy. |
| **AWS-SHARED-02** / DEP-01, AWS-01 | What networking and secret delivery will connect Lambda to Atlas? The initial smoke test does not include a DB connection. | Emirhan should compare feasible networking/egress options with their costs; determine TLS, a scoped DB user, and Secrets Manager/runtime version access with Efe. Proposal: verifiable connectivity without opening a global allowlist; if no suitable path exists, keep DEP-01 open. | **Emirhan**; Efe API/data decision, Umut negative access testing. | **6 November proposal/plan record; verification before full AWS-01 acceptance** | Network path and cost rationale, secret access/rotation approach, deploy/runtime privilege separation, `ok/connected`, and unauthorized access denial. No URI/password/token is written into the record. |
| **AWS-SHARED-03** / AWS-02, FR-16, NFR-04 | With which API routes, JWT flow, and origins will the mock frontend switch to live mode? The initial HTTP API exposes only IAM-health. | Proposal: keep mock mode until reviewed live endpoints are ready; define required routes and explicit CORS origins while preserving the existing FastAPI JWT/server RBAC boundary. No persistent AWS credential is given to the browser; IAM-health does not replace login. | **Barkın**; Efe API/auth, Emirhan gateway/CORS, Umut acceptance testing. | **Before AWS-02 live integration; 13 November milestone** | Route/origin/build configuration list and decision; login, 401/403, role/resource denial, and SPA deep-link tests; same source SHA, secret-free frontend configuration. |
| **AWS-SHARED-04** / R-01, R-06, W2-D02/D03, AWS-02 | How will S3 upload/completion preserve the security guarantees of the GCS header/generation contract? URL/token lifetimes and retry/abuse limits are open. | Review proposal: signed conditional create-only upload and completion/extraction bound to a verified object version; if an equivalent alternative exists, compare its guarantees and tests. Efe/Emirhan should decide headers, version binding, and lifetime/retry limits; 5,000,000 bytes and MIME/PDF signature/SHA-256 conditions are preserved. | **Efe**; Emirhan security, Kaan PDF/AI, Barkın client, Umut negative/replay tests. | **Before AWS-02 contract and live upload acceptance; 13 November** | Reviewed OpenAPI/client changes, explicit numeric lifetimes/limits; expired/tampered grant, cross-application, overwrite, invalid/oversized PDF, checksum, and duplicate completion tests. This PR does not change the current API schema. |
| **AWS-SHARED-05** / R-02, AWS-02 | How long will PDFs and all object versions, profiles/embeddings, audit records, and access logs be retained; who will verify deletion and how? | Proposal: record a justified retention period per data type/environment, the deletion/anonymization flow, and the responsible owner; preserve the synthetic data boundary until approved. An empty GCS snapshot or a seven-day CloudWatch setting is not a retention decision for all data. | **Efe**; Emirhan storage/security, Kaan AI data; relevant data-owner approval and Umut deletion testing. | **Before live upload acceptance and real data use; AWS-02 decision tracking on 13 November** | Retention table by data type/version, deletion authority, and verification evidence; no personal data or raw provider content is added to the decision record. |
| **AWS-SHARED-06** / NFR-06, AWS-02/03 | How will PDF/AI work in Lambda be protected across timeouts, post-response termination, and retries? The initial template targets only a 15-second health smoke check. | Options: in-request execution with measured bounds, or durable asynchronous execution with a persistent job record. Proposal: persistent state and recoverable execution for long PDF/AI jobs; queue/worker services and numeric timeout/retry bounds are not finalized without Kaan/Efe/Emirhan review. | **Kaan**; Efe data/API, Emirhan runtime/cost, Umut failure tests. | **AWS-02 design/implementation 13 November; AWS-03 live failure tests 16–20 November** | Selected execution approach, rationale, and bounds; evidence that the application is preserved on interruption, errors/reprocessing are visible, and no duplicate runs are produced. `BackgroundTasks` alone is not durability evidence. |
| **AWS-SHARED-07** / R-04, FR-09/10/15/18, AWS-02/03 | How do retries/interruptions affect the audit and notification side effects of a human transition? | Proposal: a replay-safe approach for authorized human transitions and persistent audit/notification events; Oğuzhan/Efe/Emirhan should decide the outbox/dedup option and concurrency behavior. The rule that AI cannot initiate Offer/Rejected or any other transition is preserved; the notification provider is not changed merely because of moving to AWS. | **Oğuzhan**; Efe API/data, Emirhan runtime/notification infrastructure, Umut acceptance testing. | **13 November integration decision; 16–20 November live workflow acceptance** | Decision and contract link; tests for a single successful transition/single eligible event, concurrent/duplicate requests, delivery failure visibility, and messages that do not leak AI content. |
| **AWS-SHARED-08** / AWS-01–05, AWS-PLAN-02 | How will the new staging selection, cost, and remaining acceptance items be tied to the shared schedule? A free-plan/positive-credit statement is not budget/alert approval. | Proposal: Emirhan submits a scope/cost/alert and credit-exhaustion proposal; Efe incorporates the remaining AWS-01 items and AWS-02/03 impact into the plans with the affected owners. Selected staging services and the broader application target are stated separately. Upgrading to a paid plan, shutting down GCP, and migrating data are not automatically approved. | **Efe**; Emirhan cloud/cost, Barkın/Kaan/Oğuzhan/Umut for their respective delivery impacts. | **6 November scope/cost decision; relevant approval before initial resources/deployment; 13 November milestone tracked** | Budget/monitoring proposal and approval link; owner/date/evidence for remaining work, and alignment across current Charter/personnel/project/WBS/PERT/Gantt documents. Expected dates are not completion claims. |

#### Expected input by contributor

- **Efe:** product/API/data and schedule coordination; decision/proposal for AWS-SHARED-01/04/05/08, domain input for other shared items. A PR author does not approve their own PR from their account; Efe's human decision is recorded as a dated statement/comment.
- **Emirhan (`Emoli22`):** technical proposals for IAM/OIDC, networking, secrets, upload security, runtime/cost, and the GCP rollback/separate shutdown decision, starting with AWS-SHARED-02. Records choices within his domain with rationale, and shared choices with responses from the required owners.
- **Barkın (`magicontroll`):** live UI/API, CORS, signed headers, and user-facing error behavior for AWS-SHARED-03 and 04.
- **Kaan (`kaant7`):** PDF/AI execution, verified objects, data minimization, and retention impact for AWS-SHARED-06 and 04/05.
- **Oğuzhan (`OuzhanYldrtan`):** state/audit/notification side effects and the human decision boundary for AWS-SHARED-07.
- **Umut (`umuterginkaya`):** test gate (especially AWS-SHARED-01), all relevant negative/replay/interruption scenarios, and the distinction between actual results and acceptance.

Repository reviewer access for these accounts was verified during this preparation; a
reviewer request is neither an opinion nor an approval. Each contributor may respond
only to items within their domain; a single general Approve does not close all shared
decisions.

#### Response and closure format

Each response includes the following fields: **decision ID; selected option or
counter-proposal; rationale; affected API/code/plan/test; tracking owner and date;
input from other required owners; decision/review/test link**. Any item without a
response remains open; one member's proposal is not presented as another member's
approval. Conflicts are escalated back to the relevant decision owners.

A record is marked as accepted only with a dated decision from the required owners and
the corresponding contract/plan/test update; actual implementation and live test
acceptance are evidenced separately. If an item is rejected, its rationale and next
step are preserved. Merging a PR alone is neither a decision nor product acceptance.

**Acceptance boundary of this PR:** Opening the eight topics for review in a single
record with owner/date/evidence expectations and recording the relevant reviewer
requests. This PR does not modify application code, infrastructure, CI, OpenAPI, or
weekly progress reports; remediation checkboxes and existing local changes are out of
scope. Source requirements: FR-04/05/09/10/15/16/18, NFR-04/05/06/07/09; tasks
W4-06/#26, DEP-01, and AWS-01–05. Live AWS settings/deployments were not inspected in
this work.

##### Response from Barkın Yılmaz (`magicontroll`) — 6 November 2026

This section records the dated input of Barkın Yılmaz solely for the frontend domain (`AWS-SHARED-03` tracking ownership, `AWS-SHARED-04` client review, and `AWS-SHARED-08` frontend delivery impact); it does not substitute for the decisions or approvals of the other owners (Efe, Emirhan, Kaan, Oğuzhan, Umut).

**9 November 2026 — PR #55 technical correction:** The AWS-SHARED-03 base URL,
route, and fallback descriptions below were updated in accordance with Emirhan's
review; this correction is not a new approval on behalf of Barkın or other owners.
The [original record of the 6 November response](https://github.com/bufubro-1/HireTrack/blob/8d60c1b18f7299dee83493cde70adafb53569010/docs/decisions.md)
is preserved. Acceptance scenarios are in the dated addendum below.

- **AWS-SHARED-03 (Live UI/API routes, JWT flow, CORS, and build settings):**
  - **Selected option / proposal:** Keep `VITE_USE_MOCKS=true` during the initial synthetic smoke phase until reviewed live endpoints are verified in staging; in live integration mode (`VITE_USE_MOCKS=false`), expose the defined `/v1` routes while preserving the existing FastAPI JWT bearer (`Authorization: Bearer <access_token>`, in-memory/RAM only) and server-side RBAC boundary. No persistent AWS credential is provided to the browser; the IAM-health route does not replace user login.
  - **Rationale:** The frontend clients (`frontend/src/auth.ts`, `jobs.ts`, `requisitions.ts`, `applications.ts`) default to `http://localhost:8000/v1` when `VITE_API_BASE_URL` is omitted; `/v1` is the API path prefix. In a live staging build, an explicit real HTTPS API base URL ending with `/v1` must be provided alongside `VITE_USE_MOCKS=false`; the localhost default is not a staging setting. At the API Gateway / FastAPI layer, the following **10 endpoints** called by the client and their CORS headers must be enabled:
    - Public/candidate endpoints: `GET /v1/jobs`, `GET /v1/jobs/{job_id}`, `POST /v1/applications`, `POST /v1/applications/{application_id}/resume-upload-initiation`, `POST /v1/applications/{application_id}/resume-upload-completion`.
    - Staff endpoints: `POST /v1/auth/login`, `GET /v1/auth/me`, `GET /v1/requisitions`, `POST /v1/requisitions`, `POST /v1/requisitions/{requisition_id}/publish`. After login, a session is not established unless `/auth/me` succeeds; logout clears the in-memory client session and makes no HTTP logout call.
    - Contract distinction: `PATCH /v1/requisitions/{requisition_id}` from the earlier list is not called by the current client. If this additional OpenAPI endpoint is included in gateway scope, it is recorded separately as **10 client endpoints + 1 contract endpoint = 11 endpoints**; it is not included in the 10-endpoint scope of the client smoke test.
    - API CORS: For the frontend origin (`http://127.0.0.1:5173` and the CloudFront/Amplify staging origin), allow `GET, POST, PATCH, OPTIONS` methods and `Authorization, Content-Type, X-Application-Upload-Secret, X-Upload-Completion-Token` request headers.
    - CloudFront/Amplify SPA routing: Only `GET/HEAD` navigations for known client routes should resolve to `/index.html` (`200 OK`, `text/html`); `/jobs/:id`, `/jobs/:id/apply`, and `/staff` are deep-link examples. Do not apply a distribution-wide 403/404 → 200 HTML rewrite; `/v1/*` API responses, missing JS/CSS/other assets, unknown paths, and access-denied responses remain outside the fallback. Dynamic route matching must not cover file/asset paths.
  - **Affected API/code/plan/test:** `frontend/src/auth.ts`, `frontend/src/jobs.ts`, `frontend/src/requisitions.ts`, `frontend/src/applications.ts`, `frontend/src/Application.tsx`, `frontend/src/LiveRequisitions.test.tsx`, `frontend/src/LiveApplication.test.tsx`, `docs/frontend/FRONTEND_HANDOFF.md`.
  - **Tracking owner and date:** Barkın Yılmaz (`magicontroll`), 6 November 2026 (client preparation completed; AWS-02 live staging verification target: 13 November 2026).
  - **Input from other required owners:** Efe (API/auth route approval), Emirhan (API Gateway/CloudFront/CORS configuration), Umut (live 401/403, role/resource denial, and SPA deep-link acceptance testing) — **awaiting**.
  - **Decision/review/test link:** Week 4 PR [#51](https://github.com/bufubro-1/HireTrack/pull/51) (`cdf1b26`) and Week 5 branch `origin/feature/w5-candidate-application-upload` (`39b181a`, Vitest `62/62 PASS`).

- **AWS-SHARED-04 (S3 signed upload headers, create-only/version binding, and client error/retry behavior):**
  - **Selected option / client review input:** On the client side, a provider-agnostic header forwarding model and an in-memory-only secret/token storage model were selected and implemented.
  - **Rationale:**
    - The 3-step client in `frontend/src/applications.ts` forwards the `upload_headers` dictionary from the `POST /v1/applications/{application_id}/resume-upload-initiation` response directly to the signed `PUT` request (merging it with the `Content-Type: application/pdf` default). Thus, when the backend returns S3 signed conditional headers (`If-None-Match: *`, `x-amz-checksum-sha256`, or `x-amz-meta-*`) instead of GCS (`x-goog-if-generation-match: 0`), no frontend code change is required; only the S3 bucket CORS rule needs to allow the `PUT` method and the signed `upload_headers` from the frontend origin.
    - Before submission, the client enforces `application/pdf`, `0 < size <= 5_000_000` bytes, and Web Crypto `SHA-256` (`computeResumeSha256`) validation.
    - `upload_secret` and `completion_token` are kept only in component memory (`useRef`), with zero writes to `localStorage`/`sessionStorage`.
    - On storage (`PUT` `503`/network error) or completion (`401`/`409`/`422`/`503`) failure, `Application.tsx` does not make a new `POST /v1/applications` call (preventing duplicate applications); it hides the `Edit details` button, offers only `Retry resume upload` (`Özgeçmiş yüklemeyi tekrar dene`), and on `401` requests a new signed URL using the in-memory `upload_secret`. Only a safe error message (`detail` / `error.message`) is shown to the user; signed URLs or internal error traces are not exposed on screen.
  - **Affected API/code/plan/test:** `frontend/src/applications.ts`, `frontend/src/Application.tsx`, `frontend/src/LiveApplication.test.tsx` (6 contract tests: 201→PUT→202, 503 retry, 401 token refresh, >5 MB and 422 TR error display, AbortController cancellation).
  - **Tracking owner and date:** Tracking owner Efe; frontend client review: Barkın Yılmaz (`magicontroll`), 6 November 2026 (AWS-02 target: 13 November 2026).
  - **Input from other required owners:** Efe (OpenAPI S3 header/version contract and lifetime/retry limits), Emirhan (S3 bucket policy/CORS and signed URL security), Kaan (PDF/AI reads via verified S3 object version), Umut (negative/replay acceptance tests) — **awaiting**.
  - **Decision/review/test link:** `origin/feature/w5-candidate-application-upload` (`39b181a`, `frontend/src/LiveApplication.test.tsx`, `62/62 PASS`).

- **AWS-SHARED-08 (Shared schedule, cost, and Weeks 5–9 frontend delivery impact):**
  - **Selected option / delivery impact input:** The AWS-PLAN-02 schedule (`AWS-01` 6 November, `AWS-02` 13 November, `AWS-03` 16–20 November, `AWS-04` 23–27 November, `AWS-05` 30 November) is feasible from the frontend perspective without creating extra effort or schedule slippage.
  - **Rationale:** Week 4 staff auth/requisitions (`#51` / `cdf1b26`) and Week 5 live candidate application + signed PDF upload client (`39b181a`) are complete. Weeks 6–7 live staff candidate listing, stage transitions (`POST /v1/applications/{id}/stage-transitions`), interview/analytics, and decision-gate views will proceed against the existing API contract and align with the AWS-02/03 gates.
  - **Affected API/code/plan/test:** `docs/PROJECT_PLAN.md`, `docs/PERSONEL_PLAN.md`, `docs/planning/WBS.md`, `docs/frontend/FRONTEND_HANDOFF.md`.
  - **Tracking owner and date:** Tracking owner Efe; frontend delivery impact confirmation: Barkın Yılmaz (`magicontroll`), 6 November 2026.
  - **Input from other required owners:** Efe, Emirhan, Kaan, Oğuzhan, Umut — **awaiting for their respective domains**.
  - **Decision/review/test link:** `origin/feature/w5-candidate-application-upload` (`39b181a`, `docs/reports/barkin/WEEK_05_REPORT.md`).

##### AWS-SHARED-03 — Review acceptance scenarios — 9 November 2026

Current acceptance expectations for the [Base URL](https://github.com/bufubro-1/HireTrack/pull/55#discussion_r4515049171),
[route list](https://github.com/bufubro-1/HireTrack/pull/55#discussion_r4515049183),
and [SPA fallback](https://github.com/bufubro-1/HireTrack/pull/55#discussion_r4515049194)
comments:

1. **Build and route inventory:** Barkın/Efe match the 10 calls above with the four
   Axios clients at the same source SHA; Emirhan records the gateway mapping. The real
   HTTPS base URL of the staging build ends with `/v1`; browser requests do not go to
   localhost. If the additional PATCH route is exposed, separate contract scope and
   authorization tests are recorded.
2. **Login and publish smoke test:** With synthetic authorized staff, verify the flow
   `POST /v1/auth/login` → `GET /v1/auth/me` with Bearer token →
   `POST /v1/requisitions` → `POST /v1/requisitions/{requisition_id}/publish`
   → public `GET /v1/jobs/{job_id}`. If `/auth/me` fails, no session is established;
   a missing/invalid token returns 401, an unauthorized role returns 403, and a
   rejected publish does not modify the requisition. The JWT is kept in RAM only.
3. **Deep-link positive test:** Directly opening/refreshing the known `/jobs/:id`,
   `/jobs/:id/apply`, and `/staff` routes returns HTML and 200; a GET body loads the
   application, and HEAD returns the HTML content type without a body.
4. **Fallback negative test:** A nonexistent JS or CSS asset returns 403/404 and does
   not return 200 with index HTML. An unknown path, an unauthorized resource, an API
   401/403/404 response, and a POST to a client path also do not enter the HTML
   fallback.

**Follow-up:** Barkın client/build; Efe API/auth; Emirhan gateway/CORS/fallback;
Umut negative and smoke acceptance. **Target:** Before AWS-02 live integration,
13 November. These scenarios are **PENDING**; no live AWS test was run in this
correction. The environment, source SHA, command, and actual results will be linked
to PR #55 and the relevant owner's current weekly report. This correction does not
approve other shared AWS decisions or authorize deployment.

### WF-API-01 — Four missing API/test scopes — 8 November 2026

The user requested resolution of the assessment, pipeline, scorecard, and
notification tests that remained open after W5 PR #57.
This is a separate scope expansion; it does not retroactively alter the
historical W5 verification records below or the progress of other members.

- **User preference — scorecard:** Implementation of integer 1–5 for
  `technical_score` and `communication_score` in the test, required `feedback`,
  and a single immutable submission was selected; the product proposal is
  submitted for review.
- **User preference — manager:** A recruiter can transition applications; a
  manager can do so only if explicitly authorized for the application. Read
  authorization does not grant write authorization. The local representation is
  the `transition_manager_ids` ObjectId list; no assignment-management API was
  added in this work and it is submitted for separate review.
- **Transition implementation:** According to Oğuzhan's six-forward-transition
  matrix, the state, audit reference, and candidate-safe notification event are
  written in a single Mongo update. A race returns `409`, an invalid pair `422`;
  a repeated transition produces no second event. Administrator and service
  actors are denied. Internal human rationale is stored in the dedicated decision
  record; audit and notification records contain no raw free-form text.
- **Assessment:** Only the current run's minimized structured record is read;
  the score is computed with the existing `score_v1` code.
  Missing/corrupt/unknown evidence is not presented as a successful result.
  No new model call or automatic hiring decision was added.
- **Notification boundary:** A persistent `pending` event and a safe read API
  exist; provider selection, delivery, outbox worker, and retry/retention
  decisions remain under Oğuzhan/Emirhan review. `pending` does not mean sent.

User selections are not interpreted as technical model/assignment decisions or
as reviews by other members. Efe/Oğuzhan/Kaan/Emirhan/Umut review their
respective domains through PR #57. AWS topics are tracked in
[PR #58](https://github.com/bufubro-1/HireTrack/pull/58), reserved for Emirhan.

### W5-E01–06 — Local implementation and live acceptance gates — 8 November 2026

AWS-SHARED references belong to the separate [AWS decision proposal PR #55](https://github.com/bufubro-1/HireTrack/pull/55).
This W5 deliverable does not include that PR's proposal text or approval.

The user requested implementation of Efe's W5 completion plan from the
conversation. The initial instruction covered local implementation. The user
subsequently authorized the W5 task branch, fetch, commit/push, and opening a
draft PR separately; deploy authorizations from earlier conversations do not
carry over to this task. The [W5 report](reports/efe/WEEK_05_REPORT.md) is the
current record of task/test/decision evidence.

- **AWS-SHARED-01:** Application/upload tests were added to the existing CI
  gates. Out-of-scope assessment/pipeline/scorecard/notification tests still
  fail; no new test exception or deployment permission was granted.
- **AWS-SHARED-04:** The adapter for S3 conditional PUT, checksum validation,
  and reading from an exact object version is ready locally. Upload
  secret/URL/completion lifetimes and attempt limits are required configuration;
  no production default was assigned. Efe/Emirhan decision, Kaan/Barkın/Umut
  review, and real SDK/bucket verification remain open.
- **AWS-SHARED-05:** No retention duration or lifecycle/deletion policy is
  considered approved. Old object references from renewed intents are preserved
  for cleanup. Before real data use and live upload acceptance, a policy by data
  type/version, responsible owner, and deletion evidence will be recorded by
  Efe/Emirhan/Kaan/data owner.
- **AWS-SHARED-06:** Persistent pending work, a time-bounded worker claim,
  attempt history, and conditional writes preventing stale worker results are
  present. Runtime/SDK composition, lease/retry values, scheduling, and live
  recovery await Kaan/Efe/Emirhan/Umut acceptance; the web process does not
  start a worker.
- **AWS-SHARED-02/08:** Atlas networking/secrets/OIDC, budget, and AWS-01
  completion evidence were not verified in this task. The 13 November AWS-02
  target is preserved; Efe/Emirhan record the schedule impact of missing gates.

The single-organization decision for reads has been implemented. Representing
interviewer membership via the `interviewer_ids` ObjectId list, revoking the old
completion token on grant renewal, and allowing a single accepted resume per
application are review proposals from this local implementation, not joint team
approval or live acceptance.

### AWS-PLAN-02 — Same-day setup and Weeks 5–9 implementation tracking — 6 November 2026

**User direction:** Completing the AWS setup today is targeted; implementation is ongoing. The requested output is to leave no task/dependency gaps in the planning files. This is neither a claim that setup is complete nor that services have been finalized; this documentation task executes no cloud/code/CI changes.

**Schedule and tracking:** The [current project plan](PROJECT_PLAN.md) tracks AWS-01 on **6 November today** (Emirhan), AWS-02 upload/runtime integration on **6–13 November** (Efe), AWS-03 live quality gate on **16–20 November**, test report on **22 November** (Umut), AWS-04 demo/rollback/freeze on **23–27 November**, acceptance on **29 November** (Emirhan; Efe coordination), and AWS-05 submission on **30 November** (Efe). Personnel/WBS/PERT/Gantt link to the same IDs and gates; prior weeks are preserved. Week 5 API development, local/synthetic testing, and CI deliverables continue.

**Decision gate:** Efe/Emirhan record services, region, access, and budget today before setup; Barkın reviews frontend/API, Kaan reviews PDF/AI, and Umut reviews testing impact. AWS-01 is infrastructure/health/access acceptance of the current working build; it is separate from AWS-02 real upload integration and AWS-03 full-product live acceptance. Invalid or incomplete evidence does not count as success. If today's setup or the 13 November milestone slips, Efe/Emirhan record the blocker and next-week impact the same day; no new hour-effort/capacity is fabricated. Actual implementation/decision/test evidence is linked to the relevant task and the same weekly report; GCP shutdown/data migration awaits separate authorization.

**Direct-to-`main` push authorization — 6 November:** In this conversation, the user explicitly requested pushing the nine planning files under AWS-PLAN-02 directly to `main` as a single commit. A normal fast-forward push will be used instead of a PR workflow for this task; this instruction is neither a GitHub review record nor a general team process change. Application code/CI, live AWS resources, and existing remediation changes are out of scope; no force-push or protection bypass is performed. No direct conversation permalink exists; the source commit carries this dated instruction and document verification evidence.

### AWS-DOC-01 — AWS migration decision and open service selections — 6 November 2026

**Source:** In this task conversation, the user requested an immediate GCP → AWS migration, chose to keep service selections open and update management and technical documents together, and then requested execution of the plan. No direct conversation permalink exists. This statement sets the provider direction; it is neither a team review nor approval of specific AWS services.

**Initial decision:** AWS is the target provider. The 18 October Cloud Run and W2-D03 GCS selections are the prior baseline for future deployment planning; their historical decisions/evidence are preserved. The initial AWS-DOC-01 record left services, account/region, budget, and networking open. The current staging scope is in the dated record below. MongoDB Atlas, AI/email decisions, and product scope are preserved.

**Ownership:** Efe coordination/API/data/schedule; Emirhan service, IAM/OIDC, networking, and cost proposal; Barkın frontend integration; Kaan PDF/AI recovery; Umut synthetic acceptance scenarios. Proposals do not count as joint approval until required reviews are recorded.

**Dependencies:** W4-06 / [Issue #26](https://github.com/bufubro-1/HireTrack/issues/26), DEP-01, R-01/R-02/R-06, and W2-D02/D03 remain open. GCS/Secret Manager references in the older queue rows below reflect the existing contract or prior provider dependency; an AWS equivalent is not presumed implemented. OpenAPI still uses GCS headers/generations; contract adaptation requires separate API/security review and testing.

**AWS-DOC-01 scope and acceptance (initial documentation update):** This work updated documentation only; it did not modify code, CI, cloud/GitHub settings, data, or remediation checkboxes, and it ran no deployment. AWS access/deployment was **UNVERIFIED** at that check; this record is not live acceptance. The implementation schedule is now in AWS-PLAN-02 above and the current project plan; actual setup/test evidence is awaited separately. Live acceptance requires deploying the API/frontend from the same commit, `ok/connected` health, negative authorization/upload checks, interruption recovery, sanitization, and rollback evidence. Data migration and GCP shutdown are authorized separately. Review evidence is linked to this record, to the relevant Issue/Project when authorized, and to the owners' current weekly reports.

**6 November 2026 — staging decision:** The CLI verified the `HireTrack` project, the `eu-north-1` profile region, and the active Free plan. For initial synthetic staging, Lambda/API Gateway HTTP API/ECR, CloudFront/private S3, Secrets Manager, and CloudWatch Logs were selected. The initial deployment is planned via manual CLI; live upload and Atlas connectivity depend on separate acceptance steps. [Selections and remaining gates](architecture/AWS_TRANSITION.md#synthetic-staging-decisions--6-november-2026) are opened for review by the relevant owners. W4-06 / #26, DEP-01, and upload/retention decisions remain open until implementation and acceptance evidence arrives.

**6 November 2026 — GCS copy decision:** The [read-only inventory](architecture/AWS_TRANSITION.md#gcs-inventory-and-copy-decision--6-november-2026) found no live, noncurrent, or soft-deleted objects in the staging bucket. For this point-in-time inventory, the GCS → S3 object copy step is skipped. If new uploads are possible, the check is repeated before cutover. Shutting down or deleting the GCP resource and the R-02 retention policy are not closed by this decision.

### Week 4 PR integration decision — 6 November 2026

In this task conversation, the user approved merging #34, #35, #36, #48, #49,
#50, and #51 into `main` via sequential merge commits while preserving existing
PR records and author history. The user granted an explicit exemption from the
independent human review requirement solely for these seven PRs. This statement
is neither a GitHub review nor product acceptance; applicable tests, current PR
head checks, and GitHub protection rules still apply. No force-push, rebase,
branch deletion, or protection bypass was approved. No direct permalink is
available for the conversation.

Approved order: **#48 → #34 → #50 → #35 → #49 → #51 → #36**.
The extended backend behaviors of #49 and the CI/BDD/integration contributions
of #35 will be preserved; the final live requisition UI will be the separate
component from #51. #50 already includes #34's audit fix; the contributions of
both PRs are preserved.

The user also explicitly approved keeping staging deployment manual.
`deploy-staging.yml` runs only via `workflow_dispatch`; OIDC, IAM, and
environment controls are unchanged. This task does not trigger a deployment.
The initial administrator, login rate limiting, #46/#47, staging, and product
acceptance remain open. No authority was given to close Issues/Projects or
check off remediation boxes; existing historical test reports are not presented
as fresh results.

### Phase 0 working agreement proposals — 28 October 2026

These items are proposals; existing contribution and weekly branch rules remain in effect. Evidence and branch table: `docs/reports/efe/PHASE_0_BASELINE_2026-10-28.md` (preserved on branch `efe_feat` @ `9842cce`; not merged to `main`).

| ID / impact | Question and proposal | Owner / required approval | Target | Status |
|---|---|---|---|---|
| HT-003-A / HT-002, HT-012, HT-020 | Continue with personal weekly branches or short-lived task branches from current `main`? Proposal: small task PRs while preserving older work; transition details and the future of existing branches are determined by their owners. | Efe; participation of all six members | 1 November check | Open; no approval |
| HT-003-B / HT-011, HT-014 | What will be the required number of reviews, required CI checks, and emergency exception authority/evidence? Proposal: independent human review and relevant passing checks; exception and bypass conditions decided separately. | Efe + Emirhan; team and QA review | 1 November check | Open; live rules unverified |
| HT-003-C / HT-001, HT-003 | Who are the GitHub/cloud administrators and what are each member's technical and administrative roles? Proposal: preserve current technical ownership and assign administrative duties as a team. | Efe + Emirhan; all six members | 1 November check | Open; administrative duties unconfirmed |

### W3-K01 audit boundary review proposal — 31 October 2026

**Decision question:** Kaan, which fields may appear in an AI audit event, and
how will it be ensured that the `anomaly` description and other free-text
fields do not carry personal data or raw provider content?

**Affected work:** W3-K01, W4-04 / [issue #27](https://github.com/bufubro-1/HireTrack/issues/27), HT-010, and FR-18.
**Decision owner:** Kaan. **Required reviews:** Efe (API/data), Emirhan
(security), Umut (synthetic tests). **Target:** 1 November W4-04 check.
**Status:** Open; the user reported on 31 October that no decision had been
made yet. Kaan's decision and review evidence are awaited; no final decision is
recorded.

The current `build_ai_audit_event` copies free-form `anomaly` text directly into
the output dictionary. For example, if a synthetic provider error contains an
email address or resume excerpt, passing it to audit storage or logs by the
caller could violate data minimization. Whether this potential flow is wired in
production has not been verified; source searches showed builder calls only in
tests. The `action`, identifier, version, and reference fields are also
free-form strings; restricting only the `anomaly` field does not prove that all
fields are safe.

**Proposal, not approval:** Remove the free-form anomaly description or generate
it from a safe predefined code; separately define the source and validation
boundary for the other text fields. Kaan is the decision owner; Efe reviews for
data/API, Emirhan for security, and Umut for synthetic negative tests. The
retention period remains open under R-02. This proposal is not team approval;
W3-K01 remains open.

**1 November 2026 — Kaan's decision:** Kaan **accepted** Efe's
`fix/27-ai-audit-boundary` (`1668065`) fix approach: free-form `anomaly` text is
rejected and only `anomaly_code` is used in service events; `action` comes only
from the `AiAuditAction` service allowlist. At Kaan's direction, the boundary
was extended to the remaining free-string fields: `entity_id`,
`input_reference`, `output_reference`, and version fields are accepted only with
whitespace-free, token-like characters (length-bounded); a rejected value is
not echoed in the error message. These patterns block sentences, email
addresses, and pasted resume text, though they cannot block a single plain word;
ensuring that identifier and version values are generated solely by the system
remains the caller's responsibility. This is **Kaan's owner decision**; Efe's
API/data review, Emirhan's security review, Umut's test review, and human PR
review are still required. The implementation is on the
`feature/27-ai-job-record` branch (not yet pushed/PR opened).

**31 October implementation note:** Because the user requested a fix, free-form
`anomaly` text was rejected with a safe error in the audit builder;
`anomaly_code` is preserved. This behavior change rejects callers that
previously passed free-form text; no such call was found in an in-repo source
scan. Synthetic negative tests were added. Boundaries for the other free-form
identifier/version/reference fields, Kaan's decision, and human review remain
open; this note is not team approval.

**31 October additional hardening:** The builder accepts only service events in
the OpenAPI `AiAuditAction` list; masked-value counts are restricted to
non-negative integers. An unsupported mask key is not echoed in the error
message. This change does not prove that free-form reference/version fields or
the actual storage/logging chain are safe; human review is awaited.

### PR #22 and #23 review evidence — 31 October 2026

On rechecking the GitHub API, [PR #22](https://github.com/bufubro-1/HireTrack/pull/22)
returned closed and merged into `main`; [PR #23](https://github.com/bufubro-1/HireTrack/pull/23)
returned closed and merged into `docs/weekly-pm-control`. The review list for
both PRs returned empty. This result is the GitHub review record and does not
cover other conversations or reviews that may exist outside it. The prior PM
exception for PR #23 is preserved in the historical record below; the delivery
history performed at user instruction for PR #22 is preserved in the row below.
No new review or approval is claimed.

### HT-021 read-only flow — 31 October 2026

Following the user's continuation instruction, a local starting implementation
using the requisition list from the current contract was prepared for
recruiter/administrator roles. JWT HS256 with a 15-minute lifetime, active-user
verification, a 32-byte minimum key, and the MongoDB `internal_users` /
`job_requisitions` collections are technical choices of this initial
implementation; they are not recorded as a team decision or review. The bcrypt
72-byte limit, alignment with the 128-character login contract, session
revocation, login rate limiting, account provisioning, and gates for operating
with real data remain open for Efe/Emirhan/Umut review. This flow does not
resolve the W2-D01 manager–application resource scope decision and does not
implement applications or human hiring transitions.

**31 October continuation:** Following the user's instruction to complete the
scope, creating requisition drafts, publishing validated drafts, and listing
only published requisitions were added to the same flow. Creation/publication
audit metadata is atomically embedded into the requisition document; transfer
to the `audit_records` collection and general audit API does not exist yet and
awaits Efe/Emirhan review. Because the older
`tests/requirements/test_uc01_requisitions.py` uses a flat
`required_qualifications` field and a synthetic static bearer token whereas
OpenAPI defines `qualifications.required` and a real JWT, the test continues to
fail without hiding this mismatch. Contract and acceptance-test alignment
remains open for Efe/Umut review; this implementation is neither joint approval
nor a completed review.

| ID | Decision / action item | Current proposal or open option | Owner and required participation | Target | Status and source |
|---|---|---|---|---|---|
| W2-D01 / W2-R08 | Human transitions, the relevant hiring manager's requisition/application scope, and the assignment API boundary will be decided together; AI cannot initiate `Offer` or `Rejected`. | Oğuzhan's six-forward-transition proposal is recorded; manager scope and shared API acceptance remain open. | Efe + Oğuzhan; Umut reviews authorization/denial tests. | Week 3 check, 25 October | **Open;** no evidence of joint acceptance or resource scope. [Efe's open work record](reports/efe/WEEK_03_REPORT.md), [workflow record](reports/oguzhan/WEEK_02_WORKFLOW.md). |
| W2-D01 / W2-R08 — 1 November addendum | Hiring manager read scope and candidate matching | In this conversation, Efe requested that a manager view all requisitions and applications within their organization and match candidates by keywords. Transition authority and matching details were not decided. | Efe + Oğuzhan; Umut test review. | Before shared API acceptance | **Partial;** Oğuzhan/QA review and the technical representation of the organization boundary remain open. UC-04 requires relevant-application scope; its impact must be submitted for joint review. |
| W2-D01 / W2-R08 — single organization | Organization scope in the initial release | In this conversation, Efe requested that the organization boundary remain a single organization; the current deployment is treated as single-organization. A hiring manager may read all requisitions and applications; this decision grants no write or state-transition authority. | Efe; Oğuzhan workflow and Umut QA review. | Before shared API acceptance | **Product decision recorded;** application read implementation and team review remain open. If multi-organization support is needed later, a separate design and security review is required. |
| W4-01 user uniqueness and initial administrator | Preparing a unique index for normalized email during deployment and safely provisioning the initial administrator | When creating a user locally, the draft verifies/creates the `uq_internal_users_email` index; existing duplicate data or missing index privileges block the operation. The production bootstrap method has not been determined. | Efe + Emirhan; Umut test review. | Before staging | **Open;** index preparation privileges, existing data checks, and the initial administrator provisioning method must be decided by the team; secrets are not written into the record. |

Tracking: [Hiring Manager scope and matching #46](https://github.com/bufubro-1/HireTrack/issues/46), [initial administrator and email index #47](https://github.com/bufubro-1/HireTrack/issues/47). These issues do not imply team acceptance.
| W3-O01 / W2-D01 | Link the six human transitions, 19 rejected pairs, and transition audit/notification side effects to API acceptance. | Oğuzhan's 25-pair matrix and seven synthetic acceptance examples in the [Week 3 report](reports/oguzhan/WEEK_03_REPORT.md) are a review proposal; no working transition endpoint exists there. | Efe product/API and manager resource relation; Oğuzhan workflow; Umut QA. | Week 3 check, 25 October | **Open;** Efe/QA approval, OpenAPI alignment, and API-level test evidence awaited. |
| W2-O02 / W2-O-D07 | Decide interviewer assignment authority, scorecard rating schema, and amendment lifecycle. | Oğuzhan preferred recruiter-only assignment and integer 1–5 + non-empty written justification per criterion; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) is closed and unmerged. Criterion names/count, separate rationale, amendment, and retention remain open. `ANALYSIS.md` also allows manager/administrator assignment, whereas UC-05 specifies recruiter only. | Efe shared product/API/data decision; Oğuzhan workflow; Barkın UI and Umut test review. | Before Week 4 contract | **Open;** Oğuzhan's preference is neither joint approval nor a working feature. [Week 3 report](reports/oguzhan/WEEK_03_REPORT.md). |
| W2-D04/D05 | Decide the 5 MB byte interpretation for PDFs, the `uncertain` vs `422` distinction on page/character overflow, and the audit `service_name` field. | Efe's 5 MB = 5,000,000 bytes interpretation is a draft; Kaan's review of the remaining fields is open. | Kaan decision owner; Efe API/data, Emirhan security, Umut test review. | Week 3 check, 25 October | **Open;** Efe's contract draft awaits Kaan/Emirhan review. [Efe's record](reports/efe/WEEK_03_REPORT.md), [Kaan's decisions](reports/kaan/WEEK_02_DECISIONS.md). |
| R-02 | Approve the GCS/Mongo retention period and deletion flow for resume, profile, embedding, and audit data. | No approved duration or deletion option is recorded in this queue yet; data owners will clarify the options. | Efe + Emirhan; Kaan reviews data/AI fields. | Week 3 check, 25 October | **Open;** no approved retention period or deletion test. [Efe's record](reports/efe/WEEK_03_REPORT.md). |
| W2-D02/D03 | Decide upload/completion secret lifetimes, retry and abuse limits, GCS generation, and signed URL policy. | API draft exists; security parameters and error tests remain open. | Emirhan security review; Efe API, Kaan PDF, Umut error tests. | Week 3 check, 25 October | **Open;** contract draft and security review are separate. [Efe's record](reports/efe/WEEK_03_REPORT.md). |
| R-04 | Decide the notification provider, retry/outbox, and failure/replay behavior. | Oğuzhan preferred a single candidate status notification event on each of the six allowed transitions; [PR #21](https://github.com/bufubro-1/HireTrack/pull/21) was not merged. Provider, retry/backoff, dedup/outbox, and delivery/retention policy have not been jointly decided. | Oğuzhan + Emirhan; Efe API, Umut test review. | Week 3 check, 25 October | **Open;** [Week 3 plan](reports/weekly_plan/WEEK_03_PLAN.md), [Week 3 workflow proposal](reports/oguzhan/WEEK_03_REPORT.md). |
| DEP-01 | Complete staging Secret Manager delivery, network access, and connected health evidence for the new Atlas credential; do not write the secret into this file. | Secret Manager delivery and staging health verification are planned; live evidence remains open. | Efe + Emirhan. | Week 3 check, 25 October | **Open;** live staging `ok/connected` has not been verified. [Efe's record](reports/efe/WEEK_03_REPORT.md). |
| W3-K01 / PR #23 | Boundary preventing free-form `anomaly` text in the AI audit builder from carrying raw resume/provider responses. | The `anomaly` parameter accepts unbounded text; a safe constant/template approach is proposed. | Kaan fix; Efe API/data, Emirhan security, Umut test review. | W4-04 acceptance, 1 November | **Kaan's decision given (1 November), implementation on branch; review open.** Prior status: **Open risk;** at the initial 25 October scan, PR #23 had no review or PM decision. Subsequently in that conversation, the PM accepted `80c040f` and bypassed human review for that PR only; [PR #23](https://github.com/bufubro-1/HireTrack/pull/23) was merged into the integration branch via `751b456` and [AI CI](https://github.com/bufubro-1/HireTrack/actions/runs/40213163912) passed. Chat permission is not a GitHub review; the risk was not closed. [Closure](reports/closure/WEEK_03_CLOSURE_2026-10-25.md), [W4-04](reports/backlog/WEEK_04_BACKLOG.md). |

## Priority PR review and access work

| Work item | Relevant members | Status and closure evidence |
|---|---|---|
| Scope review for [PR #22](https://github.com/bufubro-1/HireTrack/pull/22) | Kaan: AI/PDF; Oğuzhan: workflow; Emirhan: security/CI/Project; Umut: tests. | On 21 October, at user instruction, `efe_feat` (`05910bf`) was merged into local `main` via commit `7f4773a` and pushed to `origin/main`. Reviewer assignment, human review, and the GitHub status of the PR were not verified in that environment; they are tracked separately through the GitHub PR record. [Efe's report](reports/efe/WEEK_03_REPORT.md). |
| Verify GitHub accounts and reviewer access for all six members | Efe and GitHub Project administrator Emirhan. | The [Charter](CMPE331/CHARTER.md) requires the account mapping in the README. No verified mapping existed in this repository; it will be verified with private repository access and updated in the [root README](../README.md). |
| Week 3 personal reports | All six members own their respective records. | As of 25 October, the `WEEK_03_REPORT.md` files for Efe, Oğuzhan, and Barkın were on `main`; Kaan's was initially on the PR #23 branch, then merged into the integration branch via `751b456` and awaiting `main`. Umut has a [topic-based QA report](reports/umut/WeekThreeQAReport.md). Emirhan's Week 3 personal report was not present. Missing report and Project evidence remain open in the [closure record](reports/closure/WEEK_03_CLOSURE_2026-10-25.md); success is not recorded on someone else's behalf. |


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
