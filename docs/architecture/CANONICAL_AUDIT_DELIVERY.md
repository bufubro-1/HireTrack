# Canonical audit delivery — PM decisions and implementation review

**Decision date:** 16 November 2026<br/>
**Tracking:** #89 / DEL-06-01, parent #73; FR-18, UC-04/05/07/08 and NFR-05/06.<br/>
**Status:** PM ACCEPTED; independent runtime/security, AI and QA reviews PENDING.
Implementation, runtime operation and acceptance are not established.

## Authority and existing design

Efe Emin Uzundemir (`@bufubro-1`) explicitly accepted choices **1A, 2A, 3A and
4A** in the 16 November task conversation and requested a PR for the relevant
owners to review. This records Efe's acceptance only; reviewer assignment or
domain responsibility does not establish anyone else's approval. No conversation
permalink is available.

[SDD-D01](../decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026)
already selects separate append-only `audit_records` as the canonical source,
owning-document durable intents and preservation of existing embedded `_audit`
history. This record selects implementation directions within that design,
without introducing a queue service, business-history rewrite or retention job.

Verified baseline: `0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`.

| Observed source | Current gap |
|---|---|
| [Workflow audit builder](../../backend/app/application_workflow.py) | Produces event IDs; other producers do not consistently do so. |
| [Recruitment events](../../backend/app/recruitment.py), [administrative reads](../../backend/app/applications.py), [AI events](../../backend/app/ai/audit.py) | Several event forms lack a persisted event ID; some rely on owning-document context for entity identity. |
| [Bootstrap](../../backend/app/bootstrap_admin.py) | Records `management_command` with `actor_id: bootstrap_admin`; it does not identify the historical human operator. |
| [AuditRecord contract](../../api/openapi.yaml) | Currently lists only `human_user/service`, omits an explicit actor-ID property, and still permits a free-form `anomaly` field. These require deliberate contract alignment, not inferred compliance. |

This is static source evidence, not a new runtime test or a finding that an
existing public audit endpoint exposes these records. No canonical materializer
or new runtime permission is established by this decision.

## 1A — Independent bounded audit materialization command

Implement a reusable materialization core and a command that processes bounded
batches independently of SES delivery. Runtime scheduling/supervision belongs
to Emirhan's reviewed #75/#102 package. No continuously enabled job, schedule or
new process/service is created by this documentation change.

Alternative considered: execute audit delivery inside the notification dispatcher.
That reduces supervision components but couples canonical audit progress to SES
process failures. The selected independent command is easier to run, retry and
verify without sending email.

Preserve the atomic business-state/audit-intent write in each owning document.
Canonical delivery is a later step; do not replace it with uncoordinated business
and canonical dual writes. Record progress and incomplete work visibly. Any
checkpoint is an optimization, not the sole correctness mechanism: recovery must
still be safe after insertion succeeds but progress acknowledgement is lost.

## 2A — Stable producer identity and non-mutating legacy import

New events receive a stable event ID before their atomic owning-document write;
retries/replay of the same logical committed intent must not mint a second audit
identity. Retain existing workflow IDs and coordinate the common identity
convention with Kaan's AI producers and other covered producers.

For old events without IDs, derive a reproducible identity from an explicit stable
source locator, such as the source collection, owning-document ID and immutable
event position. Do not hash candidate content or overwrite historical `_audit`
entries to attach identifiers. Different persisted events must not collapse merely
because they share actor/action/time values.

Alternative considered: deliver only new ID-bearing events and defer the older
history. The PM selected legacy coverage without rewriting the source, rather
than presenting a partial canonical history as complete.

The exact identity encoding, namespace, timestamp normalization and compatibility
with the API's ID format require implementation review. Preserve source provenance
and verify any existing canonical record against the expected source identity and
normalized allowed metadata. Do not silently truncate an identity, assume every
duplicate-key error is a successful replay, or overwrite a differing existing row.

Normal canonical delivery is insert-only. A genuine replay leaves the existing
record unchanged; an identity/payload mismatch creates a visible safe inconsistency
result. Concurrent consumers must converge on one record per persisted source
intent. Stable source positions require preservation of historical ordering;
unexpected source changes must be detected/disclosed, not silently reinterpreted.

No legacy-data migration, cleanup, TTL or deletion is executed here. Coordinate
owning-document deletion/late-write implications with #146; pointer-only reads
or a completed materialization pass do not establish that separate gate.

## 3A — Preserve management-command actor identity explicitly

Extend the reviewed canonical/API actor model to represent `management_command`
in addition to `human_user` and `service`. Keep explicit controlled actor identity
for human/command events and the required service name for service events.
The exact conditional schema, field names and public projection require contract
review before implementation acceptance.

Alternative considered: map management commands into a named service actor.
The PM selected the explicit command type to preserve the source's meaning and
avoid an undocumented actor-category conversion.

For historical bootstrap events, record only the known command identity.
Do not invent a human operator ID, substitute the new administrator as the actor,
or relabel a command as an AI service. Any future operator-attribution enhancement
needs its own reviewed source evidence. This actor-type addition grants no new
application role, read scope or hiring-transition capability.

## 4A — Visible per-event failure; continue other valid events

Normalize through an explicit collection/action/field mapping. Persist only approved
actor/action/time/entity, source references, model/prompt/schema/embedding versions,
enumerated anomaly codes and approved masking counts where applicable. Do not copy
raw source documents, free-form `anomaly`/exception text, prompts, candidate content,
passwords, tokens or provider payloads into canonical data or diagnostics.

Invalid or incomplete events remain visibly **unmaterialized**. Record only a safe
source locator and controlled failure code; continue processing independent valid
events. Error handling must be durable/recoverable enough that a later checkpoint
cannot silently skip the failed event. Exact error-state storage belongs to the
implementation review; no sensitive-payload quarantine is approved.

Alternative considered: stop the entire batch at the first invalid event.
The PM selected per-event failure visibility so one bad historical entry does
not block unrelated valid events. A partial batch must not be reported as a
complete pass, and failure does not authorize changing the source or canonical
history to make validation succeed.

The current OpenAPI free-form anomaly allowance must be reconciled with the
accepted metadata-only policy. Preserve real actor/source meaning; do not invent
missing action/entity/actor data merely to satisfy the target schema. Required
context may be derived only from documented, validated owning-document mappings.

## Owner review requests

| Owner | Requested review / delivery | Current boundary |
|---|---|---|
| Efe | #89 implementation, canonical/API mapping and coordinated producer coverage. | PM choices accepted; code and acceptance pending. |
| Emirhan (`@Emoli22`) | Bounded-command runtime scheduling, effective least-privileged identity, controlled collection/index setup, insert-only canonical access and recovery/monitoring package. | Independent approval and operational enforcement unverified. |
| Kaan (`@kaant7`) | AI producer identity, source/run/version provenance, safe normalization, replay and worker integration. | Independent approval and integration evidence pending. |
| Umut (`@umuterginkaya`) | Independent historical/replay/concurrency/crash/privacy/immutability verification and #105/#106 evidence. | No execution or acceptance inferred. |

Reviewers should approve or request changes on their scoped directions and identify
the implementation deliverable, exact contract/index/permission prerequisites,
remaining disagreements and realistic ETA. The existing 16 November target is
not converted into a completion claim or a new commitment by this decision.

Public audit-read authorization must remain separately enforced server-side.
This record adds no endpoint or broader reader permission; API consumers must
review the actor/schema change before acceptance. Runtime identities must not
gain canonical update/remove/drop-index privileges merely to implement delivery.
Controlled setup and later authorized retention remain separate operations.

## Required implementation evidence

Use synthetic fixtures and exact source identities. Test:

1. New stable IDs committed with business changes; operation replay creates no
   second source intent or canonical event for the covered operation.
2. Historical ID-less events materialize reproducibly with byte-preserved source
   history; separate identical-looking source events remain distinct.
3. Concurrent materializers, repeated scans and crashes before/after insert or
   checkpoint acknowledgement converge without lost/unacknowledged events.
4. Repeated identities with differing source/allowed payloads produce a safe
   visible inconsistency and never update the existing canonical record.
5. Human/service/management-command normalization, real known identities, valid
   timestamps and safe missing/invalid-field handling match the reviewed contract.
6. Invalid-event recovery continues valid work while preserving explicit failure
   accounting; no raw payload or rejected sensitive value enters logs/errors/data.
7. Canonical immutability, source preservation, negative role/resource reads and
   unchanged human application state/transition/notification history.

Record exact targeted commands and full relevant pytest/Behave/CI selections,
source SHA, environment and actual PASS/FAIL/SKIP/undefined outcomes. Distinguish
mongomock, real local MongoDB and authorized Atlas/runtime permission evidence.
Disclose CI-file selection gaps; any CI/index/permission change needs its separately
applicable review and authorization. Link results in #89 and the owners' current
weekly reports, with independent acceptance through #105/#106.

**This PR:** Documentation/source comparison only. No application/test/OpenAPI,
dependency, CI/security, index/IAM, source-data, runtime, deployment or historical
report change. No runtime suite, materialization, migration or deletion is run.
No Issue/acceptance checkbox is completed and no merge or live execution is
authorized by this document. All three domain reviews remain pending.

References: [#89](https://github.com/bufubro-1/HireTrack/issues/89),
[AI audit privacy tests](../../backend/tests/ai/test_provider_and_audit.py),
[design audit boundary](../CMPE331/SOFTWARE_DESIGN_REPORT.md),
[MongoDB atomicity](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/),
[MongoDB unique indexes](https://www.mongodb.com/docs/manual/core/index-unique/).
Public database semantics do not establish actual Atlas roles, indexes or
runtime enforcement in this project.
