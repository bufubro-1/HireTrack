# AI audit event identity

This DEL-06-01 contract records the PM direction and v1 wire format aligned with
the canonical audit materializer and AI producer implementation in
[PR #190](https://github.com/bufubro-1/HireTrack/pull/190). It covers FR-18,
NFR-05 and NFR-06. See [Issue #89](https://github.com/bufubro-1/HireTrack/issues/89)
and the [approved AUDIT-DELIVERY-01 decision record](CANONICAL_AUDIT_DELIVERY.md).

## Source key and canonical ID

Store the complete source key as a string named `source_event_key` on each new
AI service intent and its canonical record. Encode this fixed-order array as
compact ASCII JSON (`separators=(",", ":")`) with no insignificant whitespace
and a maximum length of 140 characters:

```text
[1, application_id, run_id, worker_attempt, stage, stage_attempt, outcome]
```

| Field | Persisted source and rule |
|---|---|
| Version | Integer `1`. |
| `application_id` | The owning application ObjectId as 24 lowercase hexadecimal characters (`[0-9a-f]{24}`). |
| `run_id` | The persisted logical run identifier as 32 lowercase hexadecimal characters (`[0-9a-f]{32}`, matching `secrets.token_hex(16)`). This narrowing relative to the general 1–128 character opaque `run_id` field in OpenAPI is deliberate so v1 keys stay canonical ASCII within `maxLength: 140`. Reanalysis run IDs ([#100](https://github.com/bufubro-1/HireTrack/issues/100)) must satisfy `[0-9a-f]{32}`. Older stored records lacking this format omit `source_event_key` and fall back to legacy identity. |
| `worker_attempt` | The persisted claim number `resume.attempt` (equal to `resume.attempts[].attempt`), encoded as a positive base-10 JSON integer in `1 .. 2^31 - 1` (`2147483647`). Worker policy independently limits actual claims. |
| `stage` | One of `text_extraction`, `profile_extraction`, `assessment`, or `embedding`. There is no separate `worker` stage slot: pre-pipeline fallback failures, expired-claim closures, and extraction-only runs use `text_extraction`. |
| `stage_attempt` | The one-based stage attempt `ProcessingAttempt.attempt` (stored in `stages[].attempt`, restarting at `1` for every stage in every worker claim), encoded as a positive base-10 JSON integer in `1 .. 2^31 - 1`. Pre-pipeline fallback failures, expired-claim closures, and extraction-only runs use `1`. |
| `outcome` | The actual terminal status: `completed`, `uncertain`, `failed`, or `interrupted`. Expired-claim recovery closures (`PROCESSING_INTERRUPTED`) use `interrupted`; stage and pre-pipeline failures use `failed`. |

Compute SHA-256 over the ASCII bytes of `hiretrack:audit:ai:v1:` concatenated
directly with `source_event_key`. Use the first 12 digest bytes as the canonical
BSON ObjectId and encode them as 24 lowercase hex characters in the API. The
digest input contains only the namespace prefix and the seven-element tuple.

For example, the synthetic key

```json
[1,"0123456789abcdef01234567","0123456789abcdef0123456789abcdef",2,"assessment",1,"completed"]
```

produces canonical ID `4e04f04fb2b75f94015dcc57`.

The [OpenAPI contract](../../api/openapi.yaml) makes `source_event_key` optional
on historical AI records and scopes it to application-level AI service outcomes.
Producer and materializer validation (`ai_source_fields` and
`validate_ai_source_key` in `backend/app/ai/audit.py`) also enforces:

- `application_id` matches the owning application document `_id`.
- `action` matches the stage prefix (`ai.text_extraction.`, `ai.profile.`,
  `ai.assessment.`, or `ai.embedding.`).
- `action.endswith(".failed")` agrees with `outcome in ("failed", "interrupted")`.
  A generated action can represent an `uncertain` stage outcome.

## Supported producers, commit and replay

All three AI worker/claim write paths emit v1 keys through the shared
`ai_source_fields()` helper:

- **`process_one_assessment`** (`backend/app/assessment_worker.py`): attaches keys
  for each committed stage attempt (`stages[].attempt`, `stage_attempt.status`)
  inside the existing fenced update, and emits
  `[1, app_id, run_id, resume.attempt, "text_extraction", 1, "failed"]` for a
  pre-pipeline fallback failure (for example, rejected PDF or storage failure
  before stage execution).
- **`claim_resume_job`** (`backend/app/resume_processing.py`): emits
  `[1, app_id, run_id, resume.attempt, "text_extraction", 1, "interrupted"]` when
  closing an expired claim (`PROCESSING_INTERRUPTED`). Because both fenced
  finalization and expired-claim closure conditionally match `resume.lease_id`
  and `processing_status == "processing"` and unset `lease_id`, one claim can
  produce at most one worker-level terminal event.
- **`process_one_resume`** (`backend/app/resume_processing.py`): emits
  `[1, app_id, run_id, resume.attempt, "text_extraction", 1, status]` for the
  extraction-only path. Any previously stored unkeyed records keep legacy
  position-based identity.

See [DEL-03-02-D01](../decisions.md#del-03-02-d01--fencing-the-assessment-publication-pointer-commit--12-november-2026).

An existing canonical ID is a replay only when the canonical BSON JSON
representation of the full record (including `source_event_key`, `source`
locator, and normalized approved metadata) matches identically. A duplicate `_id`
with any differing field or a differing `_id` attempting to reuse an already
materialized `(entity_id, source.collection, source.position)` slot is reported
as a visible `inconsistent` failure without mutating the existing row. Reject a
malformed present `source_event_key` as `invalid_intent`. Existing records
without a key keep their explicit `id` (or `source_operation_id` for admin list
reads) or legacy position-based identity (`hiretrack:audit:legacy:v1:<cursor>`).

Provenance stays separate from identity: `input_reference` carries
`{object_key}#{urlencoded_object_version}` when a validated token-safe
`object_version` fits within `maxLength: 512`, or `{object_key}#sha256:{hex}`
when a verified opaque S3 version exceeds that direct budget or contains
non-token characters so distinct versions never collapse silently to the bare
object key. `output_reference` carries the published `assessment_id` on
`ai.assessment.generated` events.

## Review and implementation evidence

- Verify stable reconstruction and distinctions across applications, runs,
  worker claims, stages, attempts and outcomes, including `uncertain` results,
  pre-pipeline fallback failures and `interrupted` expired-claim recovery.
- Verify that concurrent publication, stale claims and interrupted workers
  preserve the existing fence, and confirm replay and conflict behavior without
  mutating historical `_audit` arrays.
- Verify that `source_event_key` and diagnostics contain only approved metadata
  and that the existing audit authorization boundary applies.

Implementation is proposed in [PR #190](https://github.com/bufubro-1/HireTrack/pull/190);
independent review, hosted acceptance and runtime enablement remain pending under #89.
