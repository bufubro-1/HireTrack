# AI audit event identity

This DEL-06-01 contract records the PM direction and proposes the v1 wire
format for Kaan's review. It covers FR-18, NFR-05 and NFR-06.
See [Issue #89](https://github.com/bufubro-1/HireTrack/issues/89) and the
[PM decision on PR #152](https://github.com/bufubro-1/HireTrack/pull/152#issuecomment-6961213329).

## Source key and canonical ID

Store the complete source key as a string named `source_event_key` on each
new AI service intent and its canonical record. Encode this fixed-order
array as compact ASCII JSON with no insignificant whitespace.

```text
["v1", application_id, run_id, worker_attempt, stage, stage_attempt, outcome]
```

| Field | Rule |
|---|---|
| Version | The string `v1`. |
| `application_id` | The owning application ObjectId as 24 lowercase hexadecimal characters. |
| `run_id` | The exact persisted logical run identifier. Preserve case and accept 1 to 64 characters from `A–Z`, `a–z`, `0–9`, underscore, period, colon and hyphen. A reanalysis starts with its own logical run ID. |
| `worker_attempt` | The persisted claim number as a positive base-10 JSON integer of at most ten digits. Worker policy independently limits actual claims. |
| `stage` | `text_extraction`, `profile_extraction`, `assessment` or `embedding` for a real stage attempt. Reserve `worker` for a failure without a stage-attempt record. |
| `stage_attempt` | The one-based stage attempt as a positive base-10 JSON integer of at most ten digits. Use `0` with `worker`. |
| `outcome` | The actual terminal status `completed`, `uncertain` or `failed`. A `worker` entry uses `failed`. |

Compute SHA-256 over the ASCII bytes of `hiretrack.audit.ai.v1`, a single NUL
byte, and the source key bytes in that order. Use the first 12 digest bytes
as the canonical BSON ObjectId and encode them as 24 lowercase hex characters
in the API. The digest input contains only the seven tuple fields.

For example, the synthetic key

```json
["v1","0123456789abcdef01234567","0123456789abcdef0123456789abcdef",2,"assessment",1,"completed"]
```

produces canonical ID `c4beddc9ba0a60ee8f88d202`.

The [OpenAPI contract](../../api/openapi.yaml) makes the field optional on
historical AI records and scopes it to application-level AI service outcomes.
Producer and materializer validation must also match the key to the owning
application, committed logical run and attempt, and action/outcome semantics.
Use the explicit terminal outcome from the stage record. A generated action
can represent an uncertain result.

## Commit and replay

Persist stage intents through the existing fenced application update for the
winning worker claim. Failed or uncertain results committed by that update
are eligible. For a worker-level failure before a stage record exists, use
`["worker",0,"failed"]` as the last three fields. The existing conditional
expired-claim recovery may use the same suffix for its own persisted failure
event. Fenced finalization and expired-claim closure for one claim must still
produce at most one worker-level event. A stale worker loses write authority,
and an abandoned provider call can lack a durable stage outcome.
See [DEL-03-02-D01](../decisions.md#del-03-02-d01--fencing-the-assessment-publication-pointer-commit--12-november-2026).

An existing canonical ID is a replay when the full source key and normalized
approved metadata agree. Preserve the original row and its source locator.
For keyed events, the full key identifies the source event across repeated
positions in the same owning history. A different full key or different
metadata for the same ID is a visible inconsistency. Reject a malformed
present key as an invalid event. Existing records without a key keep their
current explicit ID or the legacy position-based identity.

## Review and implementation evidence

- Verify stable reconstruction and distinctions across applications, runs,
  worker claims, stages, attempts and outcomes. Include uncertain results,
  fallback worker failures and expired-claim recovery.
- Verify that concurrent publication, stale claims and interrupted workers
  preserve the existing fence. Confirm replay and conflict behavior and
  preserve historical source arrays.
- Keep AI source/output references and version metadata separate from identity.
  Review the representation of the verified S3 object version and published
  assessment ID with the producer. Use synthetic fixtures for that review.
- Verify that the key and diagnostics contain only approved metadata and that
  the existing audit authorization boundary applies to the field.

Producer and materializer implementation, independent acceptance and runtime
enablement remain pending under #89.
