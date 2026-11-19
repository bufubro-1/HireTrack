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
`started_at`, `finished_at`. New fields, written at admission of a reanalysis run:
`resume.run_kind` (`"reanalysis"`; absent means the initial run), `resume.requested_by` (the recruiter's
user identifier) and `resume.requested_at`. A new `run_id` is 32 lowercase hexadecimal characters
(`secrets.token_hex(16)`), the format the audit identity of #184 and #190 requires.

### 2.2 Input provenance on every published result

Each new `ai_assessments` document records `input = {object_version, job_criteria_version}`: the exact resume
object version the worker read and the version of the job criteria it assessed. A published result
identifies its own input independently of the mutable application document.

`job_criteria_version` is `jc1-` plus the first 16 hexadecimal characters of the SHA-256 of the compact JSON
`{"required":[...],"preferred":[...]}` (keys in that order, list order preserved, UTF-8), computed by the
worker from the qualifications at the moment it reads them. Criteria edited later change the *current* version
but never a stored one.

**Documents written before this change have no `input`.** Their provenance is *unknown*, not "current" and
not "mismatched". It is never inferred from the mutable application (section 4).

### 2.3 History, last published result and request records

Three fields on the application document. All writes happen in the admission update (section 3), so they are
atomic with the new run.

| Field | Content | Bound |
|---|---|---|
| `ai_history[]` | one entry per *closed* run: `{run_id, run_kind, processing_status, anomaly_code, assessment_id \| null, requested_at, finished_at}`; `run_kind` is `"initial"` or `"reanalysis"`, `requested_at` is `verified_at` for the initial run | the 20 newest entries (`$push` with `$each` and `$slice: -20`) |
| `ai_last_result` | the newest *published* result of a closed run: `{run_id, assessment_id, processing_status, finished_at}`; set at admission only when the closing run published; never unset | exactly one |
| `ai_requests[]` | one entry per accepted reanalysis request: `{key_hash, actor_id, run_id, requested_at}` | the 50 newest (`$slice: -50`), at most 20 live (section 3) |

**The last published result does not depend on the history window.** `ai_last_result` is a separate field.
With one successful run followed by 20 or more failed reanalyses, the 21st admission evicts the successful
entry from `ai_history`, and `ai_last_result` still names its document. A failed or interrupted closing run
never overwrites it.

**Last successful result** (what the API shows, section 4), evaluated in this order:

1. The active run's `resume.assessment_id`, when its status is `completed` or `uncertain`.
2. Otherwise `ai_last_result`.
3. Otherwise there is none.

There is no third source and no newest-document fallback. Every candidate is validated by the pointer-only
rule (the document's `_id`, `application_id` and `run_id` match what the application records for it).

**Earlier published results.** Only the *latest* published result is guaranteed. An earlier published result is
referenced by its history entry only while that entry is inside the 20-entry window. When the entry is evicted,
its document is no longer referenced by anything: the #146 inventory classifies it `orphan_replaced_run`, a
candidate for the operator-controlled cleanup, which stays separately authorized. Phase A has no endpoint that
shows earlier results. This is a consequence of the bound and is listed as a decision in section 9.

**References that keep an assessment alive** (the cleanup of #146): `resume.assessment_id`,
`ai_last_result.assessment_id` and every `ai_history[].assessment_id`. The inventory must fail closed on a field
it does not know in `resume`, `ai_history` entries and `ai_last_result`; its known-field lists change in the
same change as this contract's implementation (the new `resume` fields `run_kind`, `requested_by`,
`requested_at`, and `ai_last_result`). A cross-application pointer stays an integrity finding.

## 3. The reanalysis operation

`POST /v1/applications/{application_id}/assessment/reanalysis`, **(PM)** with a required `Idempotency-Key`
header (1 to 64 characters from `A-Za-z0-9_.:-`, otherwise `422`) and no request body. A newly admitted request
returns `202`.

### 3.1 Authorization (PM)

Only an authenticated human **recruiter** may request reanalysis in this release. The relevant hiring manager,
the assigned interviewer, the administrator and a candidate token get `403`. The check is server-side on every
request, **including a replay**: a user who lost the role or the application scope gets `403` or `404`, not the
stored response. The existing assessment read permissions are unchanged.

### 3.2 Order of checks

Authenticate, then role (`403`), then application existence and scope (`404`), then the key format (`422`),
then replay lookup, then admission.

### 3.3 Idempotency, replay and conflict (PM)

- The key is scoped to the actor and the application. Only a hash is stored:
  `key_hash = SHA-256("hiretrack:reanalysis:v1:" + actor_id + ":" + application_id + ":" + key)`, hexadecimal.
  The raw key is never stored, logged or audited.
- **Replay lookup.** The newest `ai_requests` entry with the same `key_hash` names the original run. The replay
  is valid while that run is active, and for **24 hours after it reaches a terminal state** (closed: `completed`,
  `uncertain`, or `failed` with no retry left), **even if a newer run has started**. The run's terminal time is
  `resume.finished_at` when it is still the active run, and its `ai_history` entry's `finished_at` after a newer
  run was admitted. A run that is not found in either place is treated as expired.
- A valid replay returns `200` with `{run_id, run_kind, processing_status, requested_at}` of the original run,
  where `processing_status` is that run's current status. It creates no run and no audit event.
- After the 24 hours the same key is a new key. If the application is then eligible, it is admitted as a new
  run and a new entry is recorded; lookups use the newest matching entry.
- **Conflict.** A different key while the current run is active, or while the current run is `failed` with
  `PROCESSING_INTERRUPTED` and may still be retried by a worker, returns `409`. So does an application without
  a verified resume.
- **Limit (proposal).** At most 20 reanalyses per application in any rolling 24 hours; the next request returns
  `429`. It bounds `ai_requests`, guarantees that a run younger than the replay window cannot have left the
  history window, and protects the free-tier provider quota. A replay does not count.

### 3.4 Admission is one atomic conditional update (PM)

The application is read once. Admission is a single `update_one` whose filter fixes everything the decision
used: `_id`, `resume.run_id` (the run read), `resume.processing_status`, `resume.attempt`,
`resume.finished_at`, `resume.object_version`, and `resume.assessment_id` as read (present or absent), and the
absence of `resume.lease_id`. The run read must be *closed*. If the update matches nothing, the request is
re-read once: a matching `ai_requests` entry for the key is a replay (`200`); a different active run is `409`.

The one update writes, together:

| Operator | Fields |
|---|---|
| `$set` | `resume.run_id` (new), `resume.processing_status: "pending"`, `resume.attempt: 0`, `resume.run_kind: "reanalysis"`, `resume.requested_by`, `resume.requested_at`, `updated_at`; and `ai_last_result` only when the closing run published (`resume.assessment_id` present and status `completed` or `uncertain`) |
| `$unset` | `resume.assessment_id`, `resume.attempts`, `resume.started_at`, `resume.finished_at`, `resume.lease_id`, `resume.lease_expires_at`, `resume.anomaly_code` |
| `$push` | `ai_history` (the closing run, `$slice: -20`), `ai_requests` (`$slice: -50`), `_audit` (the event below) |

`resume.object_key`, `object_version`, `content_type`, `size_bytes`, `sha256` and `verified_at` are kept: the
reanalysis uses the *current* verified resume object. Nothing in the update touches `state`, `_transitions` or
notifications. **After the update the pending run exposes only its own metadata:** no pointer, no attempts, no
timestamps and no anomaly of the previous run. The previous run lives in `ai_history`, and its published result
in `ai_last_result`.

A fresh claim, as today, finds `pending` with `attempt` 0 and has the full three claims.

### 3.5 Audit (PM)

One durable human audit event, `ai.reanalysis.requested`, appended to `_audit` **in the same conditional write**
that admits the run. It records the actor, the application, the new `run_id` and the timestamp. A replay
creates no second event. It is a human-user event, not an AI service event. It carries no candidate content, no
raw idempotency key and no key hash.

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
| Active or retryable run, different key; or no verified resume | `409` |
| Bad or missing key | `422` |
| More than 20 in 24 hours | `429` |

**AI authority.** Reanalysis is advisory. It never changes a human pipeline state or notification history and
never initiates `Offer` or `Rejected`.

## 4. The assessment response

`GET /v1/applications/{application_id}/assessment` keeps its authorization, its `ai.assessment.viewed` audit
and every existing top-level field, which keep describing the **latest run** exactly as today. Two objects are
added:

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

`last_successful` is always present. Only `state` and `unavailable_reason` are guaranteed; the other fields
exist only when `state` is `available`.

### 4.1 Three separate states for the previous result

- `available`: a candidate exists and passed the pointer-only validation.
- `none`: no candidate reference exists (no run has published yet). An empty state in the screen.
- `unavailable`: a candidate reference exists but cannot be used: `unavailable_reason` is `reference_missing`
  (the document is gone) or `reference_mismatch` (its application or run does not match). This is the read
  outcome of the *previous result*, kept apart from `latest_run.anomaly_code`, which describes the active run.
  A newer run that is still processing is never shown as failed because of it, and there is no fallback to
  another document.

### 4.2 Provenance, with an explicit unknown

`resume_version_is_current` and `job_criteria_is_current` are **nullable booleans**:

- `true`: the result's own recorded `input` equals the current verified resume object version, or the current
  job-criteria version computed from the requisition now.
- `false`: both are known and differ. The screen says the result used an older resume or older criteria.
- `null`: unknown. The result's document has no `input` (a result published before this change). The screen
  says the input version was not recorded. `null` is not inferred from the mutable application and is never
  shown as current or as outdated.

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

- Show the last successful result with its date and provenance. Show the latest run's status separately
  whenever `latest_run.run_id` differs from `last_successful.run_id`.
- A pending, processing or failed newer run never replaces the older result and never looks like a fresh
  assessment.
- Uncertainty and anomaly codes stay visible; no new confidence threshold or hiring action.
- The candidate keeps its existing exclusion from AI results.

## 5. Worker and pipeline changes

Small, and none on the fenced publication: the worker computes `job_criteria_version` from the qualifications it
already reads, and `to_persistence` stores `input` in the assessment document. Reading the recorded resume
version is already pinned by tests (PR #185). History, `ai_last_result` and `ai_requests` are written by the
admission update, not by the worker. The worker's call currently passes no embedder; whether it should
(section 6) is a separate decision.

## 6. Semantic matching (phase B)

Phase B is gated on verified model access (#99) and on the reviewed Atlas index and runtime permissions
**(PM)**.

Per decision part 6: `gemini-embedding-001`, 768 dimensions as the starting candidate, requested explicitly and
normalized by us (the model returns unit-length vectors only at 3072), with model, dimension, text preparation
and index versions pinned together.

- A new `ai_embeddings` collection: `{application_id, run_id, assessment_id, job_id, vector[768], model,
  dimensions, normalization, text_prep_version, index_version, created_at}`, written in the same publication
  path as the result it belongs to and referenced like it. The vector never enters the response or the audit
  record.
- The Atlas vector index definition and the privileges to create it are Emirhan's, separate from the runtime
  role. The query filters by job and by the caller's resource scope on the server. Similarity is shown apart
  from the deterministic `score_v1`.
- An unavailable model, a missing index or mismatched versions give an explicit "matching unavailable" state,
  never fabricated matches.
- **What cannot be proven locally:** `$vectorSearch` needs Atlas, so the real matching path stays UNVERIFIED
  until an index and access exist. Normalization, version pinning, scope filtering and the unavailable states
  are testable offline with synthetic vectors.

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
| 10 | **Longer than the history limit.** One successful run, then 21 failed reanalyses | `ai_history` holds 20 entries and no longer lists the successful run; `last_successful` is still `available` with that result; the #146 inventory keeps its document (`referenced` through `ai_last_result`) |
| 11 | **Eviction of an earlier result.** Two published results, then enough runs to evict the first | the first becomes `orphan_replaced_run`; the second stays referenced |
| 12 | **Reset in admission.** Admission from a `completed` run with a published pointer | the pending run has no `assessment_id`, `attempts`, `started_at`, `finished_at`, lease or anomaly; `attempt` is 0; the old run is in `ai_history`; `ai_last_result` names its result; `state` and notifications are unchanged |
| 13 | **Failed closing run.** Admission from a closed `failed` run | `ai_last_result` is unchanged |
| 14 | **Conflict while retryable.** Current run `failed` with `PROCESSING_INTERRUPTED` and fewer than three attempts | `409` |
| 15 | **Limit.** The 21st request in 24 hours | `429`; replay of an earlier key still `200` |
| 16 | **Failure keeps the result.** A reanalysis fails or is uncertain | `last_successful` still shows the previous result and its date; `latest_run` shows the failure; the failed run never looks like a fresh result |
| 17 | **Legacy result.** A published result whose document has no `input` | `available`, both provenance flags `null`, the "not recorded" label; never `true` or `false` |
| 18 | **Version isolation.** Two resume object versions and two criteria versions | the flags follow each result's own `input` against the current resume and criteria |
| 19 | **No result versus unusable result.** No published run; then a pointer whose document is missing; then one whose `run_id` or `application_id` differs | `none`; `unavailable` with `reference_missing`; `unavailable` with `reference_mismatch`; in each case `latest_run` keeps its own status; no fallback to another document |
| 20 | **Roles and scope.** Hiring manager, interviewer, administrator, candidate token, out-of-scope recruiter | `403`, `403`, `403`, `403`, `404` |
| 21 | **Audit content.** The `ai.reanalysis.requested` event | actor, application, `run_id`, timestamp only; no raw key, no key hash, no content; written in the same write as the admission |
| 22 | **Inventory.** The #146 inventory with `ai_last_result` and the new `resume` fields | all known and honoured; an unknown field in `ai_last_result` stops the scan |

## 8. Plan

| Part | Depends on | Forecast |
|---|---|---|
| A. Reanalysis, history and response (sections 2 to 5), without Atlas | owner confirmation of section 9 | the date is recorded in #100 after the confirmations; independent review stays before the 27 November freeze |
| B. Embeddings and matching (section 6) | model access and key (#99), Atlas index and privileges (Emirhan), the worker embedder decision | no date until those inputs exist; the offline part can run in parallel |

## 9. Decisions requested

Already decided by the PM: the path, the recruiter-only role, the `Idempotency-Key` semantics including the
24-hour replay after a terminal state, the audit event, atomic admission, and phase A versus phase B.

Still to confirm:

1. **Efe:**
   - the limit of 20 reanalyses per application per rolling 24 hours and its `429`;
   - the key-hash scheme (section 3.3);
   - that earlier published results are kept only inside the 20-entry history window, and become cleanup
     candidates after eviction, with the latest result protected by `ai_last_result`.
2. **Barkın:**
   - the `last_successful` state object (`available`, `none`, `unavailable`) and its reasons;
   - the nullable provenance flags and the "not recorded" label;
   - that `result_date` is the publication time in UTC `Z`.
3. **Emirhan:** phase B only: `ai_embeddings` plus a vector index with setup privileges away from the runtime
   role, the index version naming, and whether the worker should pass the provider's embedder.
4. **Umut:** the acceptance table in section 7 and any missing negative case.

## 10. Not covered

No change to intake or resume replacement (Efe's flow), to the candidate-facing API, or to who may enable the
worker. A detailed history endpoint, parallel model comparison and a separate `ai_runs` collection were deferred
by the decision. Live quality of the embeddings and of the model is not established by anything in this
document.
