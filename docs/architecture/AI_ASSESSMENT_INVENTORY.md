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
the document is held (`unknown`), never offered as a candidate. The inventory reads both fields
now and fails closed on a malformed one or one with an unknown field, so the cleanup cannot treat the
newest published result as unreferenced when the fields land. The new `resume` fields of that contract
(`run_kind`, `requested_by`, `requested_at`) are added to `KNOWN_RESUME_FIELDS` in the change that writes them.

## Classes

| Class | Rule | Action |
|---|---|---|
| `unknown` | `application_id`, `run_id` (1 to 128 characters) or `attempt` (an integer of at least 1) missing or malformed; the application has no run record; the attempt is ahead of the application's claim counter; only another application points at the document; the creation time is missing or not a date, so the settle window cannot be judged; the current claim is `processing` and its `lease_expires_at` is missing or not a date, so "in flight" cannot be judged | report only, never delete |
| `referenced` | an application pointer, `ai_last_result` or a history entry names the document | keep |
| `recent` | created within the settle window (60 s by default), whether or not its application exists | hold |
| `orphan_replaced_run` | the document's run is not the application's current run | candidate |
| `in_flight` | same run, the application's claim counter equals the attempt, status `processing`, the lease still live | hold |
| `orphan_superseded` | same run, and another attempt of the run is published | candidate |
| `orphan_unpublished` | same run, the attempt is over and nothing is published yet | candidate |
| `orphan_application_missing` | the application no longer exists | candidate |

The rules are applied in this order: the document's shape; whether a pointer of its own application names
it; whether only another application points at it; whether its age can be determined; whether the application
exists; whether the application has a run record; the settle window; whether the run is the
current one; the attempt against the claim counter; the lease (an unverifiable lease of the current claim
is `unknown`); whether the run already has a published
document. A dead attempt stays an orphan while a *newer* claim of the same run holds a live lease: only the
attempt that owns the lease is in flight. Pointers to a document that does not exist are listed
separately as dangling (an integrity finding, not a deletion candidate).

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
   cannot be verified (status `processing` and `lease_expires_at` missing or not a date). The message names
   fields only. Add a field to `KNOWN_RESUME_FIELDS`, `KNOWN_HISTORY_FIELDS` or `KNOWN_LAST_RESULT_FIELDS` in the
   same change that introduces it.
   `settle_seconds` must be a finite number of seconds, zero or more; both entry points refuse anything else.
   Zero switches the settle hold off and is for tests. An operator run keeps the default or a larger value.
3. **Record the scope** (application, run, attempt and assessment identifiers) from the report, which holds
   identifiers, attempt numbers and class names only: no profile, criterion, version text, resume content
   or exception message.
4. **Re-verify each candidate** with `classify_assessment` immediately before acting on it, with fresh
   reads. It must still be a candidate; a document that became referenced, in flight or recent, or that
   disappeared, is left alone. The re-check fails closed like the scan.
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
