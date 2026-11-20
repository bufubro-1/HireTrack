# API write quiescence for synthetic cleanup

This is the data/API handoff for [#146 / AWS-SHARED-05](https://github.com/bufubro-1/HireTrack/issues/146).
Efe owns the API writer boundary, Emirhan owns the operating procedure and
datastore evidence, and Umut owns independent verification. The scope is
the approved synthetic demo application records. Review the exact release,
writer controls, operator privileges, and maintenance window before executing
the procedure. The inventory implementation and live cleanup acceptance have
their own review. [Cleanup decision](../decisions.md#aws-shared-05--operator-controlled-cleanup-for-the-synthetic-demo--18-november-2026) · [Assessment inventory PR](https://github.com/bufubro-1/HireTrack/pull/187)

## 1. Block new work

Record the approved database, S3 bucket, cleanup scope, source commit, image
digests, operator, and all paths to the API before the window. The pinned
release proposal routes public traffic through Caddy, exposes the web
listener on loopback, and allows network peers to reach the API directly.
Confirm the actual deployed topology and cover every path, including
internal clients and restart automation. [#161 composition](https://github.com/bufubro-1/HireTrack/tree/c7310854416b2827b7a6e457c7807c7f1e1a4a78)

- Block all API requests at each ingress path in the approved demo window.
  Verify bypass paths are fenced as well. Blocking only modifying HTTP
  methods leaves audit writes on scoped GET routes. Upload initiation and
  completion can create or replace upload state, and a newly accepted
  completion can queue assessment work. [Application endpoints](../../backend/app/applications.py) · [Assessment and event reads](../../backend/app/application_workflow.py)
- Stop worker claims and pause every other in-scope writer, including ad-hoc
  operator commands and any enabled audit or notification process. Confirm
  the state of each writer on every host and prevent it from restarting
  during the hold. Record the last lease expiry for worker attempts and
  allow the approved clock-skew margin. [Worker claim and recovery](../../backend/app/resume_processing.py)
- Record when each fence took effect and prove that a new synthetic intake,
  resume initiation, or completion request cannot reach the API handler
  from any previously reachable path. Use an approved synthetic probe and
  compare the corresponding stored state before and after it.

## 2. Drain accepted requests and verify service-side settlement

1. Let accepted API requests finish. Include background tasks in the drain.
   Candidate-code delivery can perform MongoDB writes after the request's
   response. Confirm graceful API shutdown or equivalent evidence for all
   accepted requests and background tasks. Record the actual exit mode and
   timestamp for each process. A forced exit, timed-out request, or lost
   reply leaves its write outcome unresolved until the datastore check
   resolves it. [Candidate-code background path](../../backend/app/candidate_access.py) · [API lifespan](../../backend/app/main.py)
2. With every writer still fenced, verify settlement on the MongoDB
   write-serving topology. An approved operator observation must cover all
   in-scope writer identities and outstanding writes or transactions,
   including delayed results from requests that timed out locally. If using
   `$currentOp`, verify its topology coverage and access first. The
   `allUsers` view requires the applicable privileges. A view limited to
   the observer's own operations cannot establish settlement. Retain
   projected counts and timestamps only. Recheck coverage after a primary
   change. A verified server-side operation bound with an approved margin
   is an alternative when it covers the actual writes. A client timeout
   supplies neither settlement evidence nor that bound. [MongoDB operation visibility](https://www.mongodb.com/docs/manual/reference/operator/aggregation/currentop/)
3. Settle direct S3 writes independently. Account for the active
   `_upload.put_expires_at` and every retired expiry, including legacy
   unknown values. Emirhan verifies either expiry or an effective
   storage-side fence for grants, and that previously accepted PUTs have
   completed. S3 checks a presigned URL when the request starts. An
   expired grant or an unchanged listing alone cannot establish that an
   earlier request has settled. [Upload intent persistence](../../backend/app/applications.py) · [S3 presigned URL expiration](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)

## 3. Hold the fences through verification

Record each item separately with its owner, UTC timestamp, exact version,
sanitized evidence, and any unresolved case. Include the ingress probes, API
drain and background-work outcome, worker process and lease state, MongoDB
settlement, and S3 grant and PUT settlement. Store no candidate content, raw
command payloads, connection strings, tokens, or signed URLs.

Proceed to inventory only when every required item is verified and the
approved source for the inventory is pinned. If any item is unknown, keep
the inventory and deletion on hold and record the missing evidence. If a
fence changes, repeat the settlement and inventory checks before further
cleanup. Keep the fences in place through the immediate reference recheck,
any separately authorized cleanup, and verification of surviving references.
Reopen access under the approved release handoff once verification passes.
[Cleanup and recovery decision](../decisions.md#aws-shared-05--operator-controlled-cleanup-for-the-synthetic-demo--18-november-2026)

## Independent verification cases

Run these cases in the separately approved synthetic environment and record
the actual commands and results.

| Case | Required evidence |
| --- | --- |
| Resume completion is in progress when ingress is fenced | A new request is blocked. Inventory stays on hold until the earlier API and MongoDB work has settled. |
| Candidate-code response returns while its background task is still active | The API drain remains incomplete until the task settles or its post-response write outcome is checked on the server. |
| MongoDB applies a write after the client times out | The server-side result is reconciled before inventory. A zero count from an observer-only view does not pass the gate. |
| A direct PUT began before the fence, or a retired grant lacks an expiry | API shutdown leaves S3 readiness unresolved until the operator has independent grant and PUT evidence. |
| A writer restarts or a standby becomes primary after evidence collection | The hold gate is invalidated until the writer fence and settlement coverage are verified again. |
