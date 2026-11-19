# AI reanalysis, result history and semantic matching — proposed contract

**Status: proposal for owner review. Nothing here is approved or implemented.** It turns the PM's
selections in [AI-DELIVERY-01](../decisions.md#ai-delivery-01--transport-and-reanalysis-decisions--16-november-2026)
(parts 3 to 6) into a reviewable data and API contract for [DEL-03-04 #100](https://github.com/bufubro-1/HireTrack/issues/100)
and the result view of [DEL-07-02 #92](https://github.com/bufubro-1/HireTrack/issues/92). It adds no
collection, index, role capability or setting by itself, and it grants no authorization.

Author: Kaan (`@kaant7`). Reviewers needed: Efe (product, API and data direction), Barkın (response
shape and screens), Emirhan (Atlas index, privileges, runtime), Umut (acceptance cases).

## 1. What exists today

Checked on `main` `3ce28e7`:

- A run is born when a resume upload is verified: `resume.run_id` is the upload intent's identifier, and
  the `resume` subdocument is written once (`resume: {$exists: false}` guards the write). There is no
  reanalysis operation.
- A finished attempt stores its own `ai_assessments` document; only the worker's fenced application
  update publishes it by setting `resume.assessment_id`. The reader returns a result only when that
  document's `_id`, `application_id` and `run_id` match the application. There is no newest-document
  fallback and this contract keeps it that way.
- `resume.attempts[]` entries carry no run identifier. An `ai_assessments` document records no input
  version (resume object version, job criteria) and no embedding vector.
- A claim is retryable while the application is `pending`, or `failed` with `PROCESSING_INTERRUPTED`
  and fewer than three attempts. The fenced update filters on `resume.run_id`, so a worker of an older
  run cannot publish into a newer one.

## 2. Data model

Keep `applications` and `ai_assessments` (decision part 3). No `ai_runs` collection.

**Active logical run** (unchanged fields): `resume.run_id`, `processing_status`, `attempt`,
`anomaly_code`, `assessment_id`, `lease_*`, `started_at`, `finished_at`. New, written at admission of a
run: `resume.run_kind` (`initial` or `reanalysis`), `resume.requested_by` (the human actor's identifier,
absent for the initial run), `resume.requested_at` and `resume.request_key_hash` (see section 3).

**Input provenance on every published result.** Each new `ai_assessments` document also records
`input = {object_version, job_criteria_version}`: the exact resume object version the worker read and the
version of the job criteria it assessed. A published result therefore identifies its own application,
run and input, independently of the mutable application document (decision part 3).

`job_criteria_version` is `jc1-` plus the first 16 hexadecimal characters of the SHA-256 of the compact
JSON `{"required":[...],"preferred":[...]}` (keys in that order, list order preserved, UTF-8), computed by
the worker from the job requisition's qualifications at the moment it reads them. Criteria edited later
change the current version but never the stored one. The provenance of any published result is read from
that result's own document, which is why it is stored there and not in the history.

**History.** `applications.ai_history[]` is append-only, bounded to the 20 newest entries, one entry for
each *closed* run:
`{run_id, run_kind, processing_status, anomaly_code, assessment_id | null, requested_at, finished_at}`.
An entry is appended only when the next run is
admitted (section 3), built from the closing run's `resume` fields. **No worker code changes for
history**: publication keeps writing `resume.assessment_id` exactly as today.

**Last successful result** is derived, never stored twice: the active run's published result when its
status is `completed` or `uncertain`; otherwise the newest `ai_history` entry that has an
`assessment_id`. Every candidate is validated by the pointer-only rule (the document's `_id`,
`application_id` and `run_id` match). A missing or inconsistent reference yields a safe "no result" with
an anomaly code, never another document's score.

**References that keep an assessment alive** (for the cleanup of #146): `resume.assessment_id` together
with every `ai_history[].assessment_id`. The operator-controlled cleanup must fail closed on a
`resume` or `ai_history` field it does not know.

## 3. The reanalysis operation

`POST /applications/{application_id}/assessment/reanalysis`, header `Idempotency-Key` (1 to 64
characters from `A-Za-z0-9_.:-`), no body. The path and the role are proposals (section 9).

- **Meaning.** A separately accepted human request to analyse again the *current* verified resume
  object with the *current* job criteria. It starts a new logical run; transient worker and stage retries
  stay inside their run (decision part 5). The initial run is not a reanalysis.
- **Admission is one atomic conditional update** of the application document, in the existing
  server-side resource scope. It succeeds only if the run it read is still the active one and is
  *closed*, that is `completed`, `uncertain`, or `failed` with no claim left (not `pending`,
  `processing`, or `failed` with `PROCESSING_INTERRUPTED` and fewer than three attempts). It then appends
  the closed run to `ai_history`, sets a new `resume.run_id` (32 hexadecimal characters), `pending`,
  `attempt` 0, the new provenance fields, and unsets the lease. It never touches `state`,
  `_transitions` or notifications.
- **Replay.** The same actor, application and `Idempotency-Key` while that run is active returns the same
  run (`200`) and creates nothing. Only a hash of the key is stored.
- **Conflict.** A different key while a run is active returns `409`. An application without a verified
  resume returns `409`. Absent or out-of-scope applications return `404` as for the other reads, and a
  disallowed role `403`. A success returns `202` with
  `{run_id, processing_status: "pending", requested_at, run_kind: "reanalysis"}`.
- **Audit.** A human event `ai.reanalysis.requested` (actor, application, new run identifier). It is not an
  AI service event and carries no content.
- **Fencing.** A late worker of the replaced run cannot publish, because its update filters on the old
  `resume.run_id`. The replaced run's orphan documents stay unreferenced unless they were published.
- **AI authority.** Nothing here changes a human pipeline state; AI results stay advisory and never
  initiate `Offer` or `Rejected`.

## 4. The assessment response

`GET /applications/{application_id}/assessment` keeps its authorization, its `ai.assessment.viewed`
audit and every existing top-level field, which keep describing the **latest run** exactly as today.
Two optional objects are added:

```json
{
  "application_id": "…", "job_id": "…", "advisory_only": true,
  "run_id": "<latest run>", "processing_status": "processing", "created_at": "…",
  "latest_run": {
    "run_id": "<latest run>", "run_kind": "reanalysis",
    "processing_status": "pending | processing | failed | completed | uncertain",
    "anomaly_code": null, "requested_at": "…", "finished_at": null
  },
  "last_successful": {
    "run_id": "…", "result_date": "…", "processing_status": "completed | uncertain",
    "is_latest": false,
    "provenance": {
      "resume_version_is_current": true,
      "job_criteria_is_current": false,
      "model_version": "…", "prompt_version": "…", "schema_version": "…"
    },
    "assessment": { "…the same body as today: profile, criteria, qualification_gaps, uncertainty…" }
  }
}
```

`last_successful` is `null` when no published result exists or its reference is inconsistent. The rules
for a screen:

- Show the last successful result with its date and provenance. Show the latest run's status
  separately whenever `latest_run.run_id` differs from `last_successful.run_id`.
- A pending, processing or failed newer run never replaces the older result and never looks like a fresh
  assessment. A `false` provenance flag means the result used an older resume object or older job
  criteria and must be labelled so.
- Uncertainty and anomaly codes stay visible; no new confidence threshold or hiring action.
- The candidate keeps its existing exclusion from AI results.

The change is additive, so the current screens keep working. The OpenAPI document changes with the
implementation, not with this proposal.

## 5. Worker and pipeline changes

Small, and none on the fenced publication: the worker computes `job_criteria_version` from the
qualifications it already reads and `to_persistence` stores `input` in the assessment document. Reading
the recorded resume version is already pinned by tests (PR #185). The worker's call currently passes no
embedder; whether it should (section 6) is a separate decision.

## 6. Semantic matching (phase B)

Per decision part 6: `gemini-embedding-001`, 768 dimensions as the starting candidate, requested
explicitly and normalized by us (the model returns unit-length vectors only at 3072), with model,
dimension, text preparation and index versions pinned together.

- A new `ai_embeddings` collection: `{application_id, run_id, assessment_id, job_id, vector[768],
  model, dimensions, normalization, text_prep_version, index_version, created_at}`, written in the same
  publication path as the result it belongs to and referenced like it. The vector never enters the
  response or the audit record.
- The Atlas vector index definition and the privileges to create it are Emirhan's, separate from the
  runtime role. The query filters by job and by the caller's resource scope on the server. Similarity
  is shown apart from the deterministic `score_v1`.
- An unavailable model, a missing index or mismatched versions give an explicit "matching unavailable"
  state, never fabricated matches.
- **What cannot be proven locally:** `$vectorSearch` needs Atlas, so the real matching path stays
  UNVERIFIED until an index and access exist. Normalization, version pinning, scope filtering and the
  unavailable states are testable offline with synthetic vectors.

## 7. Evidence this contract requires

Synthetic data only, test-first, with exact commands, counts and the mocked-versus-real scope stated:

- Reanalysis success and failure keep the previous result and its provenance; the latest failed run
  never shows as a fresh result.
- Atomic admission: replay returns the same run; a different key during an active run is `409`; two
  concurrent requests create one run; a stale worker of the replaced run cannot publish.
- Version isolation: two resume object versions and two job-criteria versions never mix; the stale flags
  follow the current resume and criteria.
- Missing, cross-application and cross-run references give a safe empty state; no newest fallback.
- Roles and scope: allowed and refused roles, out-of-scope applications, candidate exclusion; human state
  and notifications unchanged; the audit event contains no content.
- Cleanup: the referenced set covers `ai_history`.

## 8. Plan and forecast

| Part | Depends on | Forecast |
|---|---|---|
| A. Reanalysis, history and response (sections 2 to 5), without Atlas | owner answers to section 9 | about three working days after the answers; feature target 22 November (the 18 November gate was missed); independent review before the 27 November freeze |
| B. Embeddings and matching (section 6) | model access and key (#99), Atlas index and privileges (Emirhan), the worker embedder decision | no date until those inputs exist; the offline part runs in parallel |

## 9. Decisions requested

1. **Efe:** the endpoint path and the role. Proposal: recruiter and the relevant hiring manager, within
   their application scope; the assigned interviewer and the administrator cannot request (they only
   read). Alternative: recruiter only. Also confirm `Idempotency-Key` semantics (section 3), the audit
   event name, and that a request is refused while a retryable run is still active.
2. **Barkın:** the shape and names in section 4 (nesting, `latest_run`, `last_successful`,
   `provenance` flags) and the screen states for a newer pending, processing or failed run.
3. **Emirhan:** whether `ai_embeddings` plus a vector index, with setup privileges kept away from the
   runtime role, is acceptable; the index version naming; and whether the worker should pass the
   provider's embedder once embeddings are stored.
4. **Umut:** the acceptance cases in section 7 and any missing negative cases.

## 10. Not covered

No change to intake or resume replacement (Efe's flow), to the candidate-facing API, or to who may enable
the worker. A detailed history endpoint, parallel model comparison and a separate `ai_runs` collection
were deferred by the decision. Live quality of the embeddings and of the model is not established by
anything in this document.
