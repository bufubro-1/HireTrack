# AI assessment inventory and matching rules

KAA-05 input to [#146](https://github.com/bufubro-1/HireTrack/issues/146) and to the operator-controlled
cleanup decision [AWS-SHARED-05](../decisions.md#aws-shared-05--operator-controlled-cleanup-for-the-synthetic-demo--18-november-2026)
(PR #170). The inventory is **read-only**: it classifies stored AI assessments and deletes nothing. The
worker stays disabled, and a cleanup run keeps its own authorization, quiescence evidence and recorded
scope. Code: `backend/app/ai/assessment_inventory.py`. Synthetic scenarios for acceptance:
`backend/tests/ai/orphan_fixtures.py`.

## How an unreferenced assessment appears

The worker stores an `ai_assessments` document first and publishes it only through the fenced application
update that sets `resume.assessment_id`. The reader shows a result only through such a pointer, so a
document that nothing points to is invisible but still stored. Each way it happens has a fixture that
is built through the real worker, not written by hand:

| Fixture | What the worker left behind |
|---|---|
| `crashed_while_the_lease_is_live` | a document stored, the process died before the pointer commit, the lease still live |
| `crashed_and_never_retried` | the same, the lease over and nobody reclaimed the job |
| `crashed_then_retried` | attempt 1's document unpublished, attempt 2 published |
| `stale_worker_overtaken` | a worker lost its lease mid-run and a second worker published |
| `slow_insert_past_the_expiry_then_retried` | the insert finished after the lease ended, so publication was refused |
| `insert_applied_but_reported_failed` | the database applied the insert but the worker saw a client timeout |
| `application_deleted` | a published document whose application is gone |
| `replaced_run_without_history` / `replaced_run_kept_in_history` | the application moved on to a new run (the reanalysis contract), with and without a history reference |
| `legacy_document_without_an_attempt` | a document without the attempt number |

## What keeps an assessment

`resume.assessment_id`, `ai_last_result.assessment_id` and every `ai_history[].assessment_id` of **any**
application. `ai_history` and `ai_last_result` come with the reanalysis contract (PR #186, phase A, not yet
implemented): `ai_last_result` holds the newest *published* result of a closed run and protects it
independently of the bounded 20-entry history, so a result survives history eviction. The keep set is the union over all applications, not
only the document's owner: a retained application's pointer protects the document, and a pointer held only by
an application other than the document's owner is reported in `cross_references` as an integrity finding and
the document is held (`unknown`), never offered as a candidate. An application whose `_id` is not an ObjectId (MongoDB allows
embedded documents and text) never stops the scan: its references still protect their documents, and it is
reported only by a fixed marker. The inventory reads both fields
now and fails closed on a malformed one or one with an unknown field, so the cleanup cannot treat the
newest published result as unreferenced when the fields land. The fields the merged reanalysis admission writes
(`run_kind`, `requested_by`, `requested_at` on `resume`) and the recorded input of a published result
(`assessment_input` on `resume`, `input` on `ai_history` entries and on `ai_last_result`) are known, so one ordinary
reanalysis does not stop the scan; any other field still does.

## Classes

| Class | Rule | Action |
|---|---|---|
| `unknown` | invalid assessment identity, unreadable creation time, unverifiable application run, claim or publication, or a pointer held only by another application | report only, preserve |
| `referenced` | an application pointer, `ai_last_result` or a history entry names the document | keep |
| `recent` | created within the settle window (60 s by default), whether or not its application exists | hold |
| `orphan_replaced_run` | the document's run is not the application's current run | candidate |
| `in_flight` | same run, the application's claim counter equals the attempt, status `processing`, the lease still live | hold |
| `orphan_superseded` | the current run's published pointer resolves to a later attempt of the same application and run | candidate |
| `orphan_unpublished` | same run, the attempt is over and nothing is published yet | candidate |
| `orphan_application_missing` | the application no longer exists | candidate |

The inventory first validates the assessment identity (an ObjectId, an application ObjectId, a run ID of
exactly 32 lowercase hexadecimal characters (the format the API issues) and a positive integer attempt). It then checks references, creation time, application
existence and the active run ID. Outside the settle window, it verifies the application's processing status
before classifying a replaced run. For the same run, it checks the claim counter and the current lease.
Only the attempt that holds a live lease is in flight.

For a same-run assessment, a published result must have an existing pointer target for the same
application and run, with an attempt later than the assessment under review and within the claim counter.
A missing or unverifiable publication is held as `unknown`. Pointers to missing documents are also
reported as dangling so the operator can reconcile them.

## Before any action

1. **Quiescence, proven on the server.** The inventory cannot prove it: it only holds back `in_flight` and
   `recent` documents, and the settle window is a heuristic on the document's own timestamp. Follow the
   maintenance window of AWS-SHARED-05: workers stopped on every host and their leases expired with a
   clock-skew margin, API writes that affect the scope blocked and drained (including upload initiation
   and completion), and outstanding S3 PUT grants accounted for. A client timeout or a stopped process does not
   cancel a write the server already applied. Before scanning, record **verified server-side settlement**
   of outstanding MongoDB writes, or a **verified server-side operation bound plus a safety margin**; the
   worker's 15 s client-side deadline is a client setting, not such a bound. Abort before scanning if
   quiescence across MongoDB and S3 cannot be verified. Keep the API and S3 write controls in force through
   the scan, the re-check, the deletion and the verification (see also the API write hold of #146, PR #192).
2. **Fail closed.** The scan stops with `UnreadableReferences` on a `resume` field it does not know, an
   `ai_history` entry with a field outside `KNOWN_HISTORY_FIELDS`, an `ai_last_result` that is malformed or has a
   field outside `KNOWN_LAST_RESULT_FIELDS`, or a malformed `ai_history` or pointer,
   because an unknown field could be a reference. A document whose creation time is missing or not a date is
   held as `unknown`, in the scan and in the re-check. So is a document of the current claim whose lease expiry
   cannot be verified (status `processing` and `lease_expires_at` missing or not a date). The message carries only
   a count (for example `unknown resume fields (1)`), never a key: keys are data and may hold private text. Add a field to `KNOWN_RESUME_FIELDS`, `KNOWN_HISTORY_FIELDS` or `KNOWN_LAST_RESULT_FIELDS` in the
   same change that introduces it.
   `settle_seconds` must be a finite number of seconds, zero or more; both entry points refuse anything else.
   Zero switches the settle hold off and is for tests. An operator run keeps the default or a larger value.
3. **Record the scope** (application, run, attempt and assessment identifiers) from the report, which holds
   identifiers, attempt numbers and class names only: no profile, criterion, version text, resume content
   or exception message. An identifier that is not a valid one (an application whose `_id` is not an ObjectId in
   `cross_references` or `dangling`, an assessment whose `_id` is not, a `run_id` that is not the issued format)
   is replaced by a fixed marker, because malformed data may hold private text.
4. **Re-verify each candidate** immediately before acting on it. Pass the report's hex
   `assessment_id` directly to `classify_assessment`. Proceed only if the fresh result is still a candidate.
   Stop on a malformed ID or unreadable references.
5. **Candidates only.** Only the `orphan_*` classes are candidates. A deletion tool, its operator
   privileges and its authorization are not part of this change.

## Not covered

- **S3.** An assessment document stores no object key or version. Matching an assessment to the exact
  object versions of the record comes from the application's `resume` fields and is part of the
  operating procedure (Emirhan). The audit input reference currently holds the key without the version.
- **Real MongoDB and Atlas.** The evidence is mongomock with the mock provider and an injected clock.
  The inventory uses plain finds with a projection; `classify_assessment` reloads every application, which
  is fine at demo scale and would need an index on the pointer fields beyond it. A lost reply is modeled
  as an exception after an applied insert.
- **Clock skew** between the worker, the database and the operator: the live-lease test and the settle
  window use the clock the caller passes in, so run the inventory from a host whose clock is checked
  against the database (#75).
- **Reanalysis.** The `replaced_run_*` fixtures simulate the run fields a future admission would write.
