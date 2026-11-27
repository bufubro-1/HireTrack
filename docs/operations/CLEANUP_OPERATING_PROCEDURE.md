# Synthetic cleanup — operating procedure and operator access (#146)

**Status: proposal for review.** This is Emirhan's operating procedure and scoped
operator access proposal for [#146 / AWS-SHARED-05](https://github.com/bufubro-1/HireTrack/issues/146),
due 24 November 2026 per the [owner table](../decisions.md#owners-and-acceptance-evidence).
It authorizes no cleanup, no identity creation, no Atlas or AWS change and no
worker enablement. Each of those needs its own recorded approval.

Inputs, all of which must be merged and pinned before execution:

| Input | Owner | Source |
| --- | --- | --- |
| Cleanup decision and maintenance window | Efe | [AWS-SHARED-05](../decisions.md#aws-shared-05--operator-controlled-cleanup-for-the-synthetic-demo--18-november-2026) |
| API write hold, drain and settlement gates | Efe | [`CLEANUP_API_QUIESCENCE.md`](CLEANUP_API_QUIESCENCE.md) (merged in PR #192) |
| Assessment inventory and re-check | Kaan | [PR #187](https://github.com/bufubro-1/HireTrack/pull/187) (`backend/app/ai/assessment_inventory.py`) |
| Independent verification | Umut | The cases in AWS-SHARED-05 and PR #192 |

Scope is the approved **synthetic** demo data in database `hiretrack`
(`mongodb_database` default) and the resume bucket of
`infra/aws/resume-storage.yml` (prefix `resumes/`). Real candidate data is out
of scope.

## 1. Operator identities

Every identity below is separate from the runtime identity, created only for an
approved window, and removed afterwards. The runtime EC2 role keeps its current
policy (`RuntimeResumeAccessPolicy`: create-only `PutObject`, `GetObject`,
`GetObjectVersion`; no list or delete).

| Identity | Holder | Privileges | Lifetime |
| --- | --- | --- | --- |
| Atlas user `hiretrack-cleanup-observer` | Emirhan | Custom role with the cluster action `inprog` only | Temporary user; `deleteAfterDate` no later than 24 hours after the window ends |
| Atlas user `hiretrack-cleanup-operator` | Emirhan | Custom role: `find` on `hiretrack.applications`; `find` and `remove` on `hiretrack.ai_assessments` | Same as above |
| Atlas user `hiretrack-cleanup-operator` (full application retention cleanup only) | Emirhan | Additionally `remove` on `hiretrack.applications` | Separate approval and separate window |
| AWS role `HireTrackCleanupOperator` | Emirhan | Policy below; trust requires MFA; maximum session 1 hour | Created for the window, deleted afterwards |
| Verifier (Umut) | Umut | Read-only: `find` on both collections; `s3:ListBucketVersions` on prefix `resumes/` only (no `s3:GetObjectVersion`; see step 6.2) | Same window |

No cleanup identity receives `insert`, `update`, index, collection, user or
role administration in Atlas, or `s3:DeleteObject`, `s3:PutObject`,
`s3:PutBucketPolicy`, lifecycle or bucket administration in AWS. A key-only
`DeleteObject` would add a delete marker and leave the version in place, so it
is deliberately not granted.

Proposed AWS policy (`<bucket>` is the `ResumeBucketName` output):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListResumeVersions",
      "Effect": "Allow",
      "Action": "s3:ListBucketVersions",
      "Resource": "arn:aws:s3:::<bucket>",
      "Condition": { "StringLike": { "s3:prefix": "resumes/*" } }
    },
    {
      "Sid": "DeleteExactResumeVersions",
      "Effect": "Allow",
      "Action": "s3:DeleteObjectVersion",
      "Resource": "arn:aws:s3:::<bucket>/resumes/*"
    }
  ]
}
```

A CloudFormation template and guard test for this role follow in a separate
PR after this proposal is reviewed. Whether the Atlas tier in use supports
custom roles with `inprog` and `$currentOp` with `allUsers: true` is
**UNVERIFIED**. If it does not, the MongoDB settlement gate in step 3 cannot
use that path, and the window does not start until a verified server-side
operation bound is approved instead.

## 2. Before the window

1. Record the approvals: the window, the cleanup scope (assessment-only or
   full application retention), the pinned commit of the inventory, the
   operator, the verifier, the identities of section 1 and the database user
   of every in-scope writer (step 3.3).
2. Create the identities. Record their names, privileges and expiry. Never
   record passwords, connection strings or session credentials.
3. Check the operator host's clock against the database (#75). Record the
   offset and the approved clock-skew margin (proposal: 120 seconds).
4. Confirm that `CLEANUP_API_QUIESCENCE.md` section 1 lists every path to the
   API for the deployed topology.

## 3. Fence and settle

Follow `CLEANUP_API_QUIESCENCE.md` sections 1 and 2. Emirhan records this
evidence:

1. **Ingress and API.** The time each fence took effect, the synthetic probe
   result, and the exit mode of each API process.
2. **Worker.** Every worker process is stopped on every host and cannot
   restart. Record the latest `resume.lease_expires_at` of any application in
   `processing`. Wait until that time plus the skew margin has passed.
3. **MongoDB settlement.** As `hiretrack-cleanup-observer`, on the
   write-serving primary, run a projected `$currentOp` that includes idle
   sessions, and keep only the projection. The filter selects by identity and
   by open transaction, not by namespace: an idle transaction session has no
   namespace, and a commit runs against `admin`.

   ```javascript
   db.getSiblingDB("admin").aggregate([
     { $currentOp: { allUsers: true, idleConnections: false, idleSessions: true } },
     { $match: { $or: [
       { "effectiveUsers.user": { $in: [<every fenced writer identity>] } },
       { transaction: { $exists: true } } ] } },
     { $project: { opid: 1, type: 1, op: 1, ns: 1, secs_running: 1,
       "effectiveUsers.user": 1, "transaction.timeOpenMicros": 1 } }
   ])
   ```

   `<every fenced writer identity>` is the list of database users of every
   writer fenced under `CLEANUP_API_QUIESCENCE.md` section 1, recorded in
   section 2 step 1. Pass: on two runs at least 60 seconds apart, with the same
   primary (`db.hello().primary`) and replica set (`db.hello().setName`) on
   both, no operation or session of a fenced writer identity remains, and no
   open transaction remains whose identity is missing or cannot be matched to
   a non-writer identity. Record coverage: the runs target the replica set
   primary that serves writes. This check covers a replica set deployment
   only. On a sharded deployment, `mongos` cannot establish the identity of
   each write-serving shard primary, so this step is unresolved and the window
   does not start until a topology-specific check is reviewed and approved. A
   primary change or a failed run repeats this step. Never record command bodies or session identifiers.
4. **S3 grants.** Presigned PUT URLs expire after 600 seconds
   (`resume_upload_url_ttl_seconds` accepts only 600). Take the latest
   `put_expires_at` across every `_upload` and `_retired_uploads` entry in
   scope and wait until it plus the skew margin has passed. An entry with a
   missing `put_expires_at` is unresolved: exclude its application from the
   scope, or block the window until independent evidence shows that its grant
   cannot write.
5. **S3 accepted PUTs.** S3 checks expiry when a request starts, so expiry
   alone does not settle a PUT that was already accepted. Stable listings do
   not settle it either: two identical `list-object-versions` results only show
   the visible versions at two instants, while an accepted PUT can still be in
   progress. The gate passes only with one of:
   - **Verified upper bound.** A PM-approved upper bound on how long S3 keeps a
     PUT accepted before expiry in progress, verified by a synthetic test
     against the bucket. Wait until the latest `put_expires_at` plus that bound
     plus the skew margin has passed.
   - **Independent completion evidence.** A storage-side record that accounts
     for every PUT accepted before expiry for each in-scope key and shows each
     one completed or failed. A log of completed requests alone does not show
     that no other request is still open, so it needs a verified bound on log
     delivery as well. S3 data-event logging for the bucket is **UNVERIFIED**
     (not known to be enabled); enabling it is a separate approval.

   No such bound or record is established today. If neither is established,
   hold the window. `list-object-versions` results for each in-scope key are
   corroboration only: record them, and stop if any new version or delete
   marker appears after the first run or during the procedure.

Any unverified item stops the procedure before the inventory.

## 4. Inventory and manifest

1. From the pinned commit, as `hiretrack-cleanup-operator`, run
   `inventory_assessments`. It is read-only. `UnreadableReferences` stops the
   procedure; report its fixed diagnostic and field count to Kaan, never raw
   data-controlled field names.
2. Save a sanitized report: counts per class, candidates, `dangling` and
   `cross_references`. `unknown`, `dangling` and `cross_references` entries go
   to Kaan and Efe and are never deleted, in either cleanup type.
3. Build the manifest from the candidates: `assessment_id`, `application_id`,
   `run_id`, `attempt` and class. For assessment-only cleanup, also record each
   affected application's `resume.object_key` and `resume.object_version`, so
   step 6 can prove the resume is retained. For full application retention
   cleanup, record the S3 inventory of AWS-SHARED-05: every exact key, version
   ID and in-scope delete marker, including keys without a recorded version.
   An approved application whose S3 inventory is unresolved, because a key
   cannot be reconciled with its versions or a version listing fails, is
   **deferred**: record its `_id` and the reason, keep its record, and add none
   of its keys or assessments as deletion entries. Its MongoDB record holds the
   upload metadata needed to recover the inventory, so it is never deleted
   while deferred. A deferred application makes the run `INCOMPLETE`
   (step 6.5). The rest of this step and section 5 use only the approved
   applications that are not deferred.
   Also list every assessment whose `application_id` is such an application. An assessment that step 2 reports as `unknown` or in
   `cross_references` becomes an `unresolved` entry with its full identity and
   the reason; it is never deleted, and it makes the run `INCOMPLETE`
   (step 6.5). Every other one becomes a `full_retention` entry with its full
   identity. This includes the published assessment that the application's
   `resume.assessment_id`, an `ai_history[].assessment_id` or
   `ai_last_result.assessment_id` still names, which
   the orphan inventory excludes.
   Record `db.ai_assessments.countDocuments({ application_id: { $in: [<approved, not deferred application ids>] } })`.
   The number of `full_retention` entries plus `unresolved` entries must equal
   that count, otherwise stop.
4. Efe approves the manifest before any deletion. The manifest holds
   identifiers, keys, version IDs, counts and outcomes only.

## 5. Delete

MongoDB first, then S3, one manifest entry at a time. Steps 1 and 2 apply to
the orphan entries:

1. Re-check with `classify_assessment`. Continue only if the class is still the
   manifest's `orphan_*` class. Otherwise skip the entry and record it as
   **unresolved** with the new class as its reason. It stays in the manifest
   and makes the run `INCOMPLETE` (step 6.5); only an approved corrected
   manifest removes it.
2. Delete by full identity, so a document that changed in between is left alone:

   ```javascript
   db.ai_assessments.deleteOne({ _id: ObjectId("<assessment_id>"),
     application_id: ObjectId("<application_id>"), run_id: "<run_id>", attempt: <attempt> })
   ```

   Record `deletedCount`. `0` with the document gone means it was already deleted.
3. Full application retention cleanup only: delete each approved application
   that is not deferred by its manifest `_id`, and record `deletedCount`. Then
   confirm that
   `db.applications.countDocuments({ _id: { $in: [<approved, not deferred application ids>] } })`
   returns `0`. If any of them remains, stop before S3. Deferred applications
   are not deleted.
4. Full application retention cleanup only: for each `full_retention`
   assessment entry, check that its `application_id` is an approved application
   that step 3 removed, and that no retained application references it. First
   re-run `inventory_assessments` from the pinned commit once after step 3. If
   it raises `UnreadableReferences`, a retained application holds an
   unrecognized or malformed reference field: record every remaining
   `full_retention` entry as unresolved, delete none of them, and report the
   fixed diagnostic and field count to Kaan.
   Otherwise, before each entry, check all three known assessment reference fields:

   ```javascript
   db.applications.countDocuments({ $or: [
     { "resume.assessment_id": ObjectId("<assessment_id>") },
     { "ai_history.assessment_id": ObjectId("<assessment_id>") },
     { "ai_last_result.assessment_id": ObjectId("<assessment_id>") } ] })
   ```

   Continue only if the result is `0`. Then delete it by full identity, as in
   step 2. A reference, a failed query or an identity mismatch makes the entry
   unresolved: skip it and record it. Confirm that the step 4.3 count query now
   returns `0` or only the unresolved entries of step 4.3 and this step.
5. Full application retention cleanup only: before each S3 entry, check that
   no retained application references its key:

   ```javascript
   db.applications.countDocuments({ $or: [
     { "resume.object_key": "<key>" },
     { "_upload.object_key": "<key>" },
     { "_retired_uploads.object_key": "<key>" } ] })
   ```

   Continue only if the result is `0`. A match is **protected**; an
   unrecognized reference field or a failed query is **unresolved**. In both
   cases skip every version of that key, record the key, the version IDs and
   the reason, and report it to Efe. Otherwise delete each exact version and
   delete marker of the key as `HireTrackCleanupOperator`:

   ```bash
   aws s3api delete-object --bucket <bucket> --key <key> --version-id <version_id>
   ```

On interruption, keep every fence in place and repeat the same manifest from
step 1. Each step is idempotent: an application or version that is already gone
is recorded as already deleted, and the checks in steps 3 to 5 run again
before any further deletion.

## 6. Verify and reopen

1. Re-run `inventory_assessments`. No entry deleted in section 5 remains, and
   no new `dangling` or `cross_references` entry appears. Reconcile every
   manifest assessment that still exists against its recorded `unresolved`
   entry of steps 4.3, 5.1 or 5.4, with its reason. Each one counts in the
   step 5 disposition. A surviving manifest assessment without such
   a record is unresolved. `UnreadableReferences` makes this check and step 2
   unresolved.
2. Every retained application's `resume.assessment_id`, every
   `ai_history[].assessment_id` and `ai_last_result.assessment_id` still names
   an existing document. The step 1 re-run covers all three fields, reports a
   missing document as `dangling` and fails closed on an unrecognized or
   malformed reference field. For both cleanup types,
   check the stored resume of every retained application:
   - `resume` holds both `object_key` and `object_version`: the exact
     `object_key` + `object_version` pair must appear as a `Versions` entry
     (not a `DeleteMarkers` entry) in the complete `list-object-versions`
     result for that key. The listing is complete only when every page was
     read and the last response is not truncated. A missing match or an
     incomplete listing leaves that application unresolved. This check
     establishes that the version exists, not that it is readable; record it
     as existence evidence only;
   - no `resume` field (intake creates applications without one): record the
     application as **inapplicable**; this is not a failure;
   - `resume` exists but `object_key` or `object_version` is missing or
     invalid: record it as unresolved.
3. Full application retention cleanup: no approved application that is not
   deferred remains; every deferred application remains unchanged; no
   assessment of a deleted application remains except the unresolved
   entries of steps 4.3 and 5.4; and `list-object-versions` shows no manifest version or marker
   except the protected and unresolved step 5.5 entries.
4. A verification read passes only on a definite result. An error such as
   access denied, throttling or a timeout does not establish the result: that
   check is unresolved, not passed.
5. **Disposition.** The run is `COMPLETE` only when no protected, unresolved
   or deferred entry remains. Otherwise it is `INCOMPLETE`, and the evidence keeps every
   such entry with its key or ID, version IDs and reason. An `INCOMPLETE` run
   needs one of:
   - a corrected manifest approved by Efe, followed by a repeat from section 4
     with the fences still in place; or
   - a separately approved `INCOMPLETE` disposition that names each remaining
     entry and why it is kept.
6. Umut repeats steps 1 to 5 independently with the verifier identity. Before
   the first real window, Umut also runs these synthetic cases:
   - a PUT that finishes after two stable listings;
   - a retained application referencing a proposed deletion key;
   - a full-retention application whose `resume.assessment_id` names a
     published assessment, run once and then repeated;
   - a full-retention application with an `unknown` assessment, and one whose
     assessment a retained application's `ai_history[].assessment_id` or
     `ai_last_result.assessment_id` names, including a last result evicted
     from the bounded history;
   - a retained application with an unrecognized or malformed `resume`,
     `ai_history` or `ai_last_result` reference structure;
   - an interrupted run repeated with the same manifest;
   - a verification read that cannot establish its result;
   - an idle writer transaction session with no namespace, open across both
     settlement runs, which must fail step 3.3;
   - an approved application whose key cannot be reconciled or whose version
     listing fails, which must be deferred with its record kept;
   - a retained application without `resume`, recorded as inapplicable, and
     one with a partial `resume` reference, recorded as unresolved;
   - an unresolved assessment that survives step 6.1 with its recorded
     reason, and a surviving manifest assessment without one, which must be
     unresolved;
   - an orphan whose classification changes after manifest approval, which
     must be skipped as unresolved so the original manifest cannot close as
     `COMPLETE`;
   - a sharded topology, which must leave step 3.3 unresolved;
   - rejection when identity or settlement evidence is incomplete.
7. After both verifications pass and the run is `COMPLETE`, or its
   `INCOMPLETE` disposition is approved, reopen access under the approved
   release handoff. Delete the Atlas users and the AWS role, then record the
   removal.

## 7. Failure handling

| Failure | Action |
| --- | --- |
| A fence, settlement or grant check is unknown | Stop before the inventory and record the missing evidence |
| `UnreadableReferences` | Before deletion: stop. After step 5.3: record the remaining `full_retention` entries as unresolved (step 5.4). Report fixed diagnostics/counts only; Kaan updates the known fields in a reviewed change |
| A re-check class differs from the manifest | Skip the entry and record it as unresolved with the new class; the run is `INCOMPLETE` (step 6.5) until an approved corrected manifest removes it |
| MongoDB deletion succeeded but S3 deletion failed | Keep the fences in place and retry the remaining entries from the manifest, repeating the step 5.3 to 5.5 checks |
| An approved application remains, or a retained application references a deletion key or a `full_retention` assessment | Skip the affected entries, record them as protected or unresolved and report them to Efe; the run is `INCOMPLETE` (step 6.5) |
| An approved application's S3 inventory is unresolved | Defer the application: keep its record, its keys and assessments, record the reason; the run is `INCOMPLETE` (step 6.5) |
| An open transaction or writer session appears in settlement | Keep the fences in place and repeat step 3 |
| A verification read returns an error | Record the check as unresolved; do not reopen until it passes or an `INCOMPLETE` disposition is approved |
| A new S3 version or delete marker appears during the procedure | Stop and repeat step 3 and the inventory |
| A writer restarts or the primary changes | Repeat step 3 and the inventory before continuing |
| An identity outlives the window | Delete it and record the removal in #146 |

## 8. Evidence

Record each item in #146 and in Emirhan's current weekly report, with owner,
UTC time and exact revision. Keep identifiers, counts, key and version IDs and
projected operation fields only. Never record resume or candidate content,
`$currentOp` command bodies, credentials, connection strings, tokens or signed
URLs. Atlas backups and S3 versions outside the approved scope are outside
this evidence.

## 9. Not covered

The [24 November delivery handoff](CLEANUP_DELIVERY_HANDOFF.md) records the
merged inputs, separate follow-up tasks and pending approval gates. This
procedure remains a proposal for execution; its reference checks track the
current read-only inventory, including `ai_last_result.assessment_id`.

- Creating the identities, the IAM template and its guard test are separate,
  reviewed changes.
- The cleanup itself, its trigger and the worker enablement under #98 are
  separate PM decisions.
- Atlas tier capabilities (custom `inprog` roles, `$currentOp` with
  `allUsers`) and S3 data-event logging are **UNVERIFIED**.
- Live Atlas Vector Search index creation, runtime role grants, and cleanup
  execution on `ai_embeddings` remain separately authorized; see Section 10 for
  the Phase B embedding inventory and retention scope.

## 10. Phase B embedding inventory and retention scope (`ai_embeddings`)

Under DEL-03-04 (#100) Phase B (`@Emoli22` PR #186 condition 1), `ai_embeddings`
documents are personal-data derivatives tied to `(application_id, run_id,
assessment_id)` and are brought into documented inventory and retention scope
before live Atlas vectors are created:

- **Retention boundary:** `ai_embeddings` records carry the same 30-day
  post-demo synthetic retention boundary as `ai_assessments` and MUST be deleted
  together with their owning synthetic application during full application
  retention cleanup (never retained after the owning application is removed).
- **Read-only inventory before cleanup:** `inventory_embeddings` and
  `classify_embedding` in `backend/app/ai/assessment_inventory.py` classify
  `ai_embeddings` documents read-only against retained application pointers
  (`resume.assessment_id`, `ai_history[].assessment_id`,
  `ai_last_result.assessment_id`) without projecting raw `vector` values, and
  fail closed (`UnreadableReferences`) on unrecognized or malformed reference
  structures.
- **Separate authorization preserved:** Including `ai_embeddings` in inventory
  and retention scope grants no permission to delete documents, create Atlas
  indexes, or enable Phase B matching; cleanup execution remains separately
  authorized under Section 2 and AWS-SHARED-05.
