# AI reanalysis, result history and semantic matching — contract for phase A

**Status: revised proposal.** It follows the PM decision on #100
([first reanalysis release](https://github.com/bufubro-1/HireTrack/issues/100#issuecomment-7010642057)) and the
reviews of PR #186 by Efe, Umut and Barkın. Nothing here is implemented, and it grants no authorization.
Phase A (reanalysis, result history and the response contract) is what this document specifies in detail.
Phase B (semantic matching, section 6) stays gated on verified model access and on the reviewed Atlas index and
runtime permissions.

It turns the selections in [AI-DELIVERY-01](../decisions.md#ai-delivery-01--transport-and-reanalysis-decisions--16-november-2026)
(parts 3 to 6) into a data and API contract for [DEL-03-04 #100](https://github.com/bufubro-1/HireTrack/issues/100)
and the result view of [DEL-07-02 #92](https://github.com/bufubro-1/HireTrack/issues/92). It adds no
collection and no setting. It adds fields to the `applications` document and one index-free query path.

Author: Kaan (`@kaant7`). Decisions already made by the PM are marked **(PM)**. Everything else is a
proposal that needs the owner named in section 9.

## 1. What exists today

Checked on `main` `a41953b`:

- A run is born when a resume upload is verified: `resume.run_id` is the upload intent's identifier, and
  the `resume` subdocument is written once (`resume: {$exists: false}` guards the write). There is no
  reanalysis operation.
- A claim sets `resume.attempt`, `started_at`, `lease_id` and `lease_expires_at`. A claim is retryable while
  the application is `pending`, or `failed` with `PROCESSING_INTERRUPTED`, and `attempt` is below the policy
  maximum (three). Publication is one fenced update that filters on `resume.run_id`, `lease_id`,
  `processing_status: "processing"` and an unexpired lease, and sets `resume.assessment_id`.
- The reader returns a result only when the pointed document's `_id`, `application_id` and `run_id` match
  the application. There is no newest-document fallback and this contract keeps it that way.
- An `ai_assessments` document records no input version (resume object version, job criteria) and no
  embedding vector. `resume.attempts[]` entries carry no run identifier.
- The retention inventory of #146 (PR #187) keeps a document alive through the pointers it knows and fails
  closed on a field it does not know.

## 2. Data model

Keep `applications` and `ai_assessments` (decision part 3). No `ai_runs` collection.

### 2.1 Active run

Unchanged fields: `resume.run_id`, `processing_status`, `attempt`, `anomaly_code`, `assessment_id`, `lease_*`,
`started_at`, `finished_at`. Publication also sets `resume.assessment_input` (section 2.2).
Admission of a reanalysis run adds:
`resume.run_kind` (`"reanalysis"`; absent means the initial run), `resume.requested_by` (the recruiter's
user identifier) and `resume.requested_at`. A new `run_id` is 32 lowercase hexadecimal characters
(`secrets.token_hex(16)`), the format the audit identity of #184 and #190 requires.

### 2.2 Input provenance on every published result

The worker builds `input = {object_version, job_criteria_version}` from the verified resume object
version and the qualifications it actually used. It stores `input` on the assessment document and
sets `resume.assessment_input` alongside `resume.assessment_id` in the same fenced publication
update. The application-owned reference is the independent record of the expected input. Admission
copies this input to the archived references and clears it from the new run.

`job_criteria_version` is `jc1-` plus the first 16 hexadecimal characters of the SHA-256 of the compact JSON
`{"required":[...],"preferred":[...]}` (keys in that order, list order preserved, UTF-8), computed by the
worker from the qualifications at the moment it reads them. Criteria edited later change the current
version but never a stored one.

Legacy results published before this change lack input metadata on both the reference and the
assessment. Their provenance is unknown. The reader never reconstructs it from the current
application or requisition.

### 2.3 History, last published result and request records

Three fields on the application document. All writes happen in the admission update (section 3), so they are
atomic with the new run.

| Field | Content | Bound |
|---|---|---|
| `ai_history[]` | one entry per *closed* run: `{run_id, run_kind, processing_status, anomaly_code, assessment_id \| null, input, requested_at, finished_at}`. Store `input` only for a result published with recorded provenance. Use `run_kind: "initial"` and `requested_at: verified_at` for the initial run | the 20 newest entries (`$push` with `$each` and `$slice: -20`) |
| `ai_last_result` | the newest *published* result of a closed run: `{run_id, assessment_id, input, processing_status, finished_at}`; Set at admission when the closing run published. Store `input` when provenance was recorded. Keep this reference until a newer published result replaces it | exactly one |
| `ai_requests[]` | one entry per accepted reanalysis request: `{key_hash, actor_id, run_id, requested_at}` plus `terminal_status` and `terminal_at` once replaced | keep the current request and unexpired terminal requests independently of display history (section 3.3) |

**The last published result does not depend on the history window.** `ai_last_result` is a separate field.
With one successful run followed by 20 or more failed reanalyses, the 21st admission evicts the successful
entry from `ai_history`, and `ai_last_result` still names its document. A failed or interrupted closing run
never overwrites it.

**Last successful result** (what the API shows, section 4), evaluated in this order:

1. The active run's `resume.assessment_id`, when its status is `completed` or `uncertain`.
2. Otherwise `ai_last_result`.
3. Otherwise there is none.

The reader selects only an explicit published pointer. It checks the assessment's `_id`, owning
`application_id` and `run_id` against that reference, then compares both input versions with the
expected input retained on the reference (section 4.1).

**Earlier published results.** Only the *latest* published result is guaranteed. An earlier published result is
referenced by its history entry only while that entry is inside the 20-entry window. When the entry is evicted,
its document is no longer referenced by anything: the #146 inventory classifies it `orphan_replaced_run`, a
candidate for the separately authorized, operator-controlled cleanup. Phase A has no endpoint for
earlier results. The PM approved this retention boundary in section 9.

**References that keep an assessment alive** (the cleanup of #146): `resume.assessment_id`,
`ai_last_result.assessment_id` and every `ai_history[].assessment_id`. The inventory must fail closed on a field
it does not know in `resume`, `ai_history` entries and `ai_last_result`; its known-field lists change in the
same change as this contract's implementation. Recognize `run_kind`, `requested_by`, `requested_at`
and `assessment_input` on `resume`, plus `input` on `ai_history` entries and `ai_last_result`. A
cross-application pointer stays an integrity finding.

## 3. The reanalysis operation

`POST /v1/applications/{application_id}/assessment/reanalysis`, **(PM)** with a required `Idempotency-Key`
header (1 to 64 characters from `A-Za-z0-9_.:-`, otherwise `422`) and no request body. A newly admitted request
returns `202`.

### 3.1 Authorization (PM)

Only an authenticated human **recruiter** may request reanalysis in this release. The relevant hiring manager,
the assigned interviewer and the administrator get `403`; so does a user who holds the `administrator` role
besides `recruiter`, as for the human pipeline transitions. A candidate session token is not a staff credential
and gets `401`, as on every staff route. The check is server-side on every
request, **including a replay**: a user who lost the role or the application scope gets `403` or `404`, not the
stored response. The existing assessment read permissions are unchanged.

### 3.2 Order of checks

Authenticate, then check role (`403`), application existence and scope (`404`), and key format (`422`).
Look for a valid replay before evaluating new admission. For a new request, check pipeline state and
run eligibility before the rolling admission limit.

### 3.3 Idempotency, replay and conflict (PM)

- **Key.** Scope the key to the actor and application. Store the hexadecimal
  `key_hash = SHA-256("hiretrack:reanalysis:v1:" + actor_id + ":" + application_id + ":" + key)`
  using canonical 24-hex ObjectId strings for the two identifiers. Never store, log or audit the raw key.
- **Replay.** Resolve the newest matching actor-scoped `ai_requests` entry. While its run is current,
  read status and any terminal time from `resume`. Replay remains valid while the run is pending,
  processing or retryable. A terminal run remains replayable until 24 hours after its terminal time,
  even after subsequent admissions. Its terminal time is the fenced `resume.finished_at` from
  `completed`, `uncertain` or a non-retryable `failed` outcome.
- **Retention.** When a new run replaces a terminal reanalysis, copy its status and finish time into
  its `ai_requests` entry as `terminal_status` and `terminal_at` in the admission write. For replaced
  runs, replay reads those fields directly. Never use `ai_history` for replay lookup. On admission,
  prune entries outside both the replay and admission-limit windows. Preserve every entry still
  within either window. Serialized admissions and the rolling limit bound this array without a
  fixed-count eviction rule.
- **Response.** A valid replay returns `200` with the original `{run_id, run_kind, processing_status,
  requested_at}` and creates no run or event. At or after the 24-hour boundary, a reused key is
  eligible for new admission. It receives a new entry on acceptance.
- **Eligibility.** A new request requires a verified resume, a closed run and one of `Applied`,
  `Screened` or `Technical Interview`. `Offer` and `Rejected` return `409` for new admissions.
  An active or retryable run also returns `409` for a different key. A valid replay can still return
  `200` after a transition to `Offer` or `Rejected`.
- **Limit.** Admit at most 20 new reanalyses per application in the trailing 24 hours, counting
  `requested_at` values in `(now - 24 hours, now]`. An otherwise eligible request beyond this limit
  returns `429`. A replay consumes no admission slot.

### 3.4 Admission is one atomic conditional update (PM)

Use a fresh UTC timestamp to evaluate the rolling limit, update the replay records and timestamp the
admission. Admission is a single `update_one`. Its filter requires
`state: {$in: ["Applied", "Screened", "Technical Interview"]}` and matches the application scope,
`_id`, `resume.run_id`, `resume.processing_status`, `resume.attempt`, `resume.anomaly_code`,
`resume.finished_at`, `resume.object_version`, and the assessment pointer and input as read. It
requires an absent `resume.lease_id`. The run ID guard serializes admissions, including the rolling
limit and replay record changes.

If the update matches nothing, re-check authorization and re-read once. Apply the same scope, key,
terminal-time and expiry rules with a fresh clock. Return `200` only for a valid replay. Otherwise
return the current eligibility error, or `409` for the stale admission if the new snapshot is eligible.
This path creates no run and emits no audit intent.

The one update writes these fields together.

| Operator | Fields |
|---|---|
| `$set` | `resume.run_id` (new), `resume.processing_status: "pending"`, `resume.attempt: 0`, `resume.run_kind: "reanalysis"`, `resume.requested_by`, `resume.requested_at`, `updated_at` and the updated `ai_requests` array, including the closed run's replay metadata and the new request. Set `ai_last_result` only when the closing run published (`resume.assessment_id` present and status `completed` or `uncertain`) |
| `$unset` | `resume.assessment_id`, `resume.assessment_input`, `resume.attempts`, `resume.started_at`, `resume.finished_at`, `resume.lease_id`, `resume.lease_expires_at`, `resume.anomaly_code` |
| `$push` | `ai_history` (the closing run, `$slice: -20`) and `_audit` (the event below) |

`resume.object_key`, `object_version`, `content_type`, `size_bytes`, `sha256` and `verified_at` are kept: the
reanalysis uses the *current* verified resume object. Nothing in the update touches `state`, `_transitions` or
notifications. **After the update the pending run exposes only its own metadata:** no pointer, no attempts, no
timestamps and no anomaly of the previous run. The previous run lives in `ai_history`, and its published result
in `ai_last_result`.

A fresh claim, as today, finds `pending` with `attempt` 0 and has the full three claims.

### 3.5 Audit (PM)

Append one `ai.reanalysis.requested` intent to the application's `_audit` in the conditional admission
write. Give it a new BSON ObjectId in `id`. Record `actor_type: "human_user"`, `actor_id`,
`entity_type: "application"`, `entity_id`, the new `run_id` and `occurred_at`. Replays leave the
audit intent untouched.

Extend the #89 materializer (#190) to allowlist this action for human-user intents on `applications`. It
requires the explicit `id`, uses it as the immutable canonical record's `_id` and preserves the
validated `run_id` (32 lowercase hexadecimal characters). It verifies that the intent's entity ID
matches the owning application and uses the existing duplicate comparison on retries. Materialize
only the allowlisted fields. The intent and canonical record exclude the raw key, key hash, resume
content and provider data.

### 3.6 Late workers and fencing

A worker of the replaced run cannot publish: its fenced update filters on the old `resume.run_id`, and the
run was closed (so not `processing`) before admission. A document it inserted anyway stays unreferenced and the
inventory classifies it `orphan_replaced_run`. A worker of the *new* run publishes as today.

### 3.7 Responses

| Result | Status |
|---|---|
| New run admitted | `202` `{run_id, run_kind: "reanalysis", processing_status: "pending", requested_at}` |
| Valid replay | `200`, same shape, the original run's current status |
| Not a recruiter | `403` |
| Application absent or out of scope | `404` |
| Active or retryable run with a different key, missing verified resume, ineligible pipeline state or stale admission | `409` |
| Bad or missing key | `422` |
| More than 20 in 24 hours | `429` |

**AI authority.** Reanalysis is advisory. It never changes a human pipeline state or notification history and
never initiates `Offer` or `Rejected`.

## 4. The assessment response

`GET /v1/applications/{application_id}/assessment` keeps its authorization, its `ai.assessment.viewed` audit
and the existing top-level response. It adds `latest_run` and `last_successful`:

```json
{
  "application_id": "…", "job_id": "…", "advisory_only": true,
  "run_id": "<latest run>", "processing_status": "processing",
  "latest_run": {
    "run_id": "<latest run>", "run_kind": "initial | reanalysis",
    "processing_status": "pending | processing | failed | completed | uncertain",
    "anomaly_code": null, "requested_at": "2026-11-19T10:00:00Z", "finished_at": null
  },
  "last_successful": {
    "state": "available | none | unavailable",
    "unavailable_reason": null,
    "run_id": "…", "result_date": "2026-11-18T09:30:00Z",
    "processing_status": "completed | uncertain", "is_latest": false,
    "provenance": {
      "resume_version_is_current": true,
      "job_criteria_is_current": null,
      "model_version": "…", "prompt_version": "…", "schema_version": "…"
    },
    "assessment": { "…": "the existing Assessment body, nothing added" }
  }
}
```

`latest_run` is always present. Before resume verification, when no run has been created, return
`latest_run: null` alongside the existing top-level `run_id` of `not-started` and status of `pending`.
Once a run exists, `latest_run` describes that run.

`last_successful` is always present. Only `state` and `unavailable_reason` are guaranteed. The other fields
exist only when `state` is `available`.

**One effective status.** The top-level `processing_status` and `anomaly_code`, `latest_run.processing_status`
and `latest_run.anomaly_code`, `last_successful.processing_status` and the nested assessment's own status are
all the effective values of the one existing serializer, not the stored run status. The current reader reports
`uncertain` with `LOW_CONFIDENCE` for a stored `completed` result whose criteria are mostly unknown, and all of
these fields carry that value, so a client may require them to agree.

**The active run's own result.** The top-level fields keep the behavior of the pointer-only rule: no readable
published document means no content, with the existing status and anomaly. One case is new: when the active run's
published document is found and identified but its recorded input does not match the input recorded on the
reference (missing on one side, malformed or different), the top level carries no assessment content and keeps the
run's own stored status and anomaly, with a fixed `uncertainty` sentence. `last_successful` reports
`reference_mismatch`, so an unverified result is never exposed at either level.

### 4.1 Three separate states for the selected result

- `available`: the referenced document passes pointer identity, input identity and stored assessment
  schema validation. The legacy case with no recorded input on either side remains available when
  the other checks pass.
- `none`: no published result reference exists. The screen shows an empty state.
- `unavailable`: a published result reference exists but fails a read check. Return the applicable
  `unavailable_reason` without an assessment body or validation details. Leave the latest run's status
  and anomaly intact. There is no fallback to another assessment.
  - `reference_missing` when the document is absent.
  - `reference_mismatch` when the pointer identifiers differ, either input is invalid or missing on
    only one side, or the two input versions differ. A present input must contain both valid version fields.
  - `schema_mismatch` when identity checks pass and `StoredAssessment` validation fails.

### 4.2 Provenance, with an explicit unknown

`resume_version_is_current` and `job_criteria_is_current` are **nullable booleans**:

- `true`: the result's own recorded `input` equals the current verified resume object version, or the current
  job-criteria version computed from the requisition now.
- `false`: both are known and differ. The screen says the result used an older resume or older criteria.
- `null`: unknown. For a legacy result without recorded input on either side, show “Input version not
  recorded.” If the recorded input is verified but its current counterpart cannot be resolved,
  currentness is unknown.

`model_version`, `prompt_version` and `schema_version` come from the result's own document. The object
version and the criteria version themselves are not exposed.

### 4.3 What the nested `assessment` may contain

The nested `assessment` is produced by the **same serializer and allowlist** as the existing `Assessment` schema
of `api/openapi.yaml` (profile, criteria, qualification gaps, uncertainty and anomalies, advisory flag). The
unsupported fit rating stays hidden exactly as today. It adds nothing: no raw prompt or provider response, no
resume text, no vector, no object key or version, no hash, no audit data. The OpenAPI change with the
implementation names every field of the new objects and keeps the response additive.

### 4.4 Dates

`result_date` is the time the result was *published*: the `finished_at` of the run that published it (the
fenced commit time, read from `resume.finished_at` for the active run, `ai_last_result.finished_at`
otherwise). It is a UTC RFC 3339 string ending in `Z`. `requested_at` and `finished_at` in `latest_run` use the
same format.

### 4.5 Screen rules

- Show the published result with its date and provenance when `last_successful.state` is `available`.
- Before verification, `latest_run` is `null`. Show the existing waiting state. When a run exists, show
  its status separately if there is no available published result or the result belongs to a different run.
- A pending, processing or failed newer run keeps the older published result and date visible.
- A newly published `uncertain` result follows the result selector and shows its uncertainty and
  anomaly code. Existing rules for unsupported ratings and human decisions apply.
- The candidate keeps its existing exclusion from AI results.

## 5. Worker and pipeline changes

The worker computes `job_criteria_version` from the qualifications it already reads and stores
`input` in the assessment through `to_persistence`. The fenced publication writes that input
alongside the assessment pointer. It uses the existing run, lease and expiry predicates.
Reading the recorded resume version is already pinned by tests (PR #185). The admission write
owns history, `ai_last_result` and `ai_requests`. Passing the embedder remains a Phase B decision
(section 6).

## 6. Semantic matching (phase B)

Phase B is gated on verified model access (#99) and on the reviewed Atlas index and runtime permissions
**(PM)**, incorporating `@Emoli22`'s three Phase B conditions from PR #186 review `#6005342125`:

Per decision part 6: `gemini-embedding-001`, 768 dimensions as the starting candidate, requested explicitly and
normalized client-side (`l2`; the model returns unit-length vectors only at 3072), with model, dimension,
text preparation (`profile-job-v1`), and index versions pinned together.

- **Personal-data derivative & retention scope:** `ai_embeddings` documents (`{application_id, run_id,
  assessment_id, job_id, vector[768], model, dimensions, normalization, text_prep_version, index_version,
  created_at}`) are written in the same fenced publication path as the assessment result and never enter API
  responses or audit records. Because they are personal-data derivatives, they must be deleted together with
  their owning application and are covered by the `#146` read-only inventory (`inventory_embeddings` /
  `classify_embedding` in `backend/app/ai/assessment_inventory.py`) and
  [cleanup operating procedure](../operations/CLEANUP_OPERATING_PROCEDURE.md).
- **Setup vs. runtime privilege separation & worker-only API key isolation:** Runtime roles receive only
  scoped collection privileges (`insert`/`find` on `ai_embeddings` and `find`/`insert`/`update` on
  `ai_job_embeddings` for the worker via `sync_one_job_embedding`; `find` including `$vectorSearch` on
  `ai_embeddings` and `find` on `ai_job_embeddings` for the API), with zero search-index management actions.
  `GEMINI_API_KEY` remains strictly confined to the worker environment. Atlas Vector Search index creation
  (`ix_ai_embeddings_vector`) uses a separate, time-limited administrative identity as documented in
  [`docs/operations/ATLAS_VECTOR_INDEX_RUNBOOK.md`](../operations/ATLAS_VECTOR_INDEX_RUNBOOK.md).
- **Pre-filter index definition & post-search verification:** `job_id`, `application_id`, and all five
  version-pin fields (`model`, `dimensions`, `normalization`, `text_prep_version`, `index_version`) are
  declared as `filter` fields in
  [`infra/atlas/ai_embeddings_vector_index.json`](../../infra/atlas/ai_embeddings_vector_index.json) so server
  scope and embedding-space filtering execute as a true Atlas pre-filter. The API adapter
  (`execute_semantic_matching`) then performs server-side post-search verification against the caller's
  authorized application scope and current published assessment pointers (`resume.assessment_id` or
  `ai_last_result.assessment_id`), keeping semantic similarity strictly advisory and separate from
  deterministic `fit_rating`.
- **Fail-closed unavailable states & verification boundary:** Unavailable model/job vectors, missing index
  configuration, oversized scope, or version mismatches return an explicit `"unavailable"` state rather than
  fabricated matches. Normalization, version pinning, pre-filter construction, post-search verification, and
  unavailable states are tested offline with synthetic vectors; live Atlas `$vectorSearch` execution remains
  **`UNVERIFIED`** until the authorized Atlas index and runtime grants exist.

## 7. Acceptance evidence phase A requires

Synthetic data only, test-first, with exact commands, counts and the mocked-versus-real scope stated. Each row
is a case for the independent acceptance of Umut and for the implementation tests.

| # | Case | Expected |
|---|---|---|
| 1 | **Replay while active.** Same actor, application and key, run still `pending` or `processing` | `200`, the same `run_id`, no new run, one audit event in total |
| 2 | **Replay after completion.** The first response was lost; the run completed; same actor and key | `200` with the original `run_id` and its terminal status, no new run, no second audit event |
| 3 | **Replay after a newer run started.** Run A closed, run B admitted, same key as A | `200` with A's identity and status, not B |
| 4 | **Replay after 24 hours.** The terminal state is older than 24 hours | The key is new: `202` with a new run if eligible |
| 5 | **Replay authorization.** Role removed or application out of scope | `403` or `404`, never the stored response |
| 6 | **Other actor, same key text** | Treated as a new key (hash includes the actor); `409` if a run is active |
| 7 | **Competing admission.** Two concurrent requests, different keys, closed run | exactly one `202`; the other re-reads and gets `409`; one new run, one history entry |
| 8 | **Competing admission, same key** | one `202`, the other `200` with the same run |
| 9 | **Late worker.** A worker of the replaced run tries to publish after admission | refused by the `run_id` filter; no pointer change; its document, if any, is `orphan_replaced_run` |
| 10 | **Longer than the history limit.** One successful run, then 21 failed reanalyses admitted across multiple days | `ai_history` holds 20 entries and no longer lists the successful run; `last_successful` is still `available` with that result; the #146 inventory keeps its document (`referenced` through `ai_last_result`) |
| 11 | **Eviction of an earlier result.** Two published results, then enough runs to evict the first | the first becomes `orphan_replaced_run`; the second stays referenced |
| 12 | **Reset in admission.** Admission from a `completed` run with a published pointer | the pending run has no `assessment_id`, `assessment_input`, `attempts`, `started_at`, `finished_at`, lease or anomaly; `attempt` is 0; the old run is in `ai_history`; `ai_last_result` names its result; `state` and notifications are unchanged |
| 13 | **Failed closing run.** Admission from a closed `failed` run | `ai_last_result` is unchanged |
| 14 | **Conflict while retryable.** Current run `failed` with `PROCESSING_INTERRUPTED` and fewer than three attempts | `409` |
| 15 | **Limit.** The 21st request in 24 hours | `429`; replay of an earlier key still `200` |
| 16 | **Failure keeps the result.** A reanalysis fails without publishing | `last_successful` still shows the previous result and its date. `latest_run` shows `failed` |
| 17 | **Legacy result.** A published result with no input metadata on the pointer or the assessment | `available`, both provenance flags `null`, the "not recorded" label; never `true` or `false` |
| 18 | **Version isolation.** A result's verified reference and stored input agree, and both current input versions have since changed | the result remains `available` and both currentness flags are `false` |
| 19 | **No result versus unusable result.** No published run; then a pointer whose document is missing; then one whose `run_id` or `application_id` differs | `none`; `unavailable` with `reference_missing`; `unavailable` with `reference_mismatch`; in each case `latest_run` keeps its own status; no fallback to another document |
| 20 | **Roles and scope.** Hiring manager, interviewer, administrator, recruiter who is also an administrator, candidate session token, absent application | `403`, `403`, `403`, `403`, `401`, `404` |
| 21 | **Canonical audit and repeat delivery.** Admit a request, replay it, then materialize twice | one source intent with an explicit ObjectId and one canonical human record with that ID and the validated `run_id`. Neither contains the raw key, key hash or candidate content |
| 22 | **Inventory.** The #146 inventory with `ai_last_result` and the new `resume` fields | recognizes the published input fields and keeps all referenced assessments. An unknown field in `ai_last_result` stops the scan |
| 23 | **Before resume verification.** Read a newly created application with no verified resume and no run | `200` with top-level `run_id: "not-started"` and `processing_status: "pending"`, `latest_run: null`, and `last_successful.state` set to `none` |
| 24 | **Invalid historical result.** The previous assessment passes pointer and input checks but fails `StoredAssessment` validation while a newer run is processing | `last_successful.state` is `unavailable` with `schema_mismatch` and no assessment body or validation details. `latest_run` stays `processing` with its existing anomaly code. No fallback |
| 25 | **Published uncertainty.** A newer run publishes a fenced `uncertain` result | `last_successful` shows that run, its publication date and uncertainty. `latest_run` shows `uncertain`. Unsupported ratings are hidden |
| 26 | **Input mismatch.** A historical pointer matches assessment, application and run IDs, but the resume version or criteria version differs, or one side is missing input | `last_successful` is `unavailable` with `reference_mismatch`. No assessment body or currentness flags. The newer run's status stays intact |
| 27 | **Replay independent of display history.** A synthetic fixture removes a terminal run from `ai_history` while its archived request is still within 24 hours | `200` with the original run ID and terminal status. At expiry, the same key is eligible for a new admission |
| 28 | **Expired key after a lost admission race.** The conditional write loses to another admission. The fresh snapshot contains the same hash only for an expired terminal run | `409` for the competing active run. No second admission, audit intent or stale `200` |
| 29 | **Closed pipeline.** Submit a new key and a valid replay on each of `Offer` and `Rejected` | new key `409`, replay `200` with the original run. Neither request starts another run or appends an audit intent |
| 30 | **Concurrent pipeline close.** The application reaches `Offer` or `Rejected` after the admission read and before the write | the conditional write matches nothing and returns `409`. No reanalysis, history entry or admission audit intent is created |

## 8. Plan

| Part | Depends on | Forecast |
|---|---|---|
| A. Reanalysis, history and response (sections 2 to 5), without Atlas | owner confirmation of section 9 | the date is recorded in #100 after the confirmations; independent review stays before the 27 November freeze |
| B. Embeddings and matching (section 6) | model access and key (#99), Atlas index and privileges (Emirhan), the worker embedder decision | no date until those inputs exist; the offline part can run in parallel |

## 9. Decisions and remaining reviews

The PM decided the endpoint, recruiter-only role, atomic admission and 24-hour replay after
terminal state, the audit action and the Phase A/B split. The [20 November decision on PR #186](https://github.com/bufubro-1/HireTrack/pull/186#issuecomment-7040781447)
also approved the active-state admission gate, rolling application limit, canonical ObjectId
key-hash inputs and 20-entry display history. The latest published result remains protected by
`ai_last_result` after eviction. Earlier evicted results become #146 cleanup candidates.

Keep terminal replay metadata in `ai_requests` independently of the display history. The
cross-application per-actor quota is a follow-up before live provider traffic under #99/#98.

Barkın supported the response names, legacy provenance label and publication date format in the
[frontend review](https://github.com/bufubro-1/HireTrack/pull/186#issuecomment-7040025181). The
added null-run and schema validation outcomes are included for frontend review. Umut reviews
the Phase A acceptance cases. Phase B still requires Emirhan's review of the vector index,
runtime privileges and the worker embedder.

## 10. Not covered

No change to intake or resume replacement (Efe's flow), to the candidate-facing API, or to who may enable the
worker. A detailed history endpoint, parallel model comparison and a separate `ai_runs` collection were deferred
by the decision. Live quality of the embeddings and of the model is not established by anything in this
document.
