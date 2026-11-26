# CLN-01 — Synthetic S3 accepted-PUT settlement test plan

Status: **proposal for review**. Tracking: [CLN-01 #229](https://github.com/bufubro-1/HireTrack/issues/229),
follow-up to #146 / AWS-SHARED-05 and #98. Owner: Emirhan. Requirements: UC-03, FR-18, NFR-04–06.

This plan answers the [PM decision of 25 November 2026](https://github.com/bufubro-1/HireTrack/issues/229#issuecomment-7163354997):
prepare an isolated synthetic S3 PUT test plan and explain what evidence would
establish that every previously accepted in-scope write completed or failed.
It does not authorize any action. Creating the test bucket or identities,
enabling CloudTrail data events, running the tests and any cleanup window each
need a separate decision. Until a settlement path below is approved and its
evidence exists, the cleanup window stays on hold
([procedure §3 step 5](CLEANUP_OPERATING_PROCEDURE.md#3-fence-and-settle)).

## 1. Problem

The runtime signs a create-only PUT (`resume_storage.py`, `create_target`):
`Content-Type: application/pdf`, `If-None-Match: *`, `x-amz-checksum-sha256`,
600-second expiry, body at most `MAX_PDF_BYTES` (5,000,000 bytes). S3 checks
the signature expiry when a request starts. A PUT that started before
`put_expires_at` can still be in progress after it. If cleanup deletes every
version of a key while such a PUT is in progress, the PUT can still complete
and leave an orphan version after verification.

What does **not** settle this:

- URL expiry alone (it only stops new requests);
- the longest transfer seen so far, or a typical CloudTrail delivery delay
  (both are observations, not bounds);
- two stable `list-object-versions` results (they show only completed
  versions at two instants).

A synthetic test can show what S3 did in the cases tried. It cannot by itself
prove that no slower case exists. Each test below states what it shows and
what it does not.

## 2. Isolated test environment (needs approval)

| Item | Proposal |
| --- | --- |
| Bucket | A new bucket from `infra/aws/resume-storage.yml` with a test-only name, same versioning, encryption, public-access block, CORS and no lifecycle. Not the staging resume bucket. |
| Signer | A temporary test role with `s3:PutObject` on the test bucket only, so the signed URL matches the runtime grant. Deleted after the run. |
| Observer | A temporary role with `s3:ListBucketVersions` on the test bucket only. |
| Deleter | A temporary role with `s3:DeleteObjectVersion` on the test bucket `resumes/*` only (for T5 and teardown). Deleted after the run. |
| Logging | CloudTrail S3 data events (`PutObject`) for the test bucket only, for tests T6–T7. Cost and trail choice need approval. |
| Data | Generated synthetic bytes in a minimal valid PDF shell. No candidate data. |
| Clock | The test host syncs with NTP; record its offset before each run. |
| Teardown | Delete every test object version, the trail selector, the roles and the bucket. Record the removal. |

Never record presigned URLs, signatures, credentials, session tokens or
request bodies. Record only: test ID, timestamps, HTTP status, S3 error code,
bytes sent, duration, version count per key, and CloudTrail event counts.

## 3. Tests

Each test uses a fresh key under `resumes/` and a URL signed with the runtime
headers above. `t_exp` is the URL's `put_expires_at`.

| ID | Case | Expected | Shows | Does not show |
| --- | --- | --- | --- | --- |
| T1 | Normal 5 MB PUT well before `t_exp` | 200, one version | Test rig matches the runtime grant | Anything about expiry |
| T2 | PUT started after `t_exp` | 403 `AccessDenied` (request expired), no version | Expiry is checked at request start | In-flight behaviour |
| T3 | PUT started 5 s before `t_exp`, body trickled so it ends 30 s, 120 s, 300 s and 900 s after `t_exp` | Record status for each | Whether S3 completes a PUT that ends after expiry, and how late it was seen to | That no later completion is possible |
| T4 | PUT started before `t_exp`, then the client stops sending | 400 `RequestTimeout` after an idle period | The idle cut-off S3 applied in this run | A bound for a client that keeps sending slowly |
| T5 | Pre-create one initial version on a fresh key, start a trickled create-only PUT (`If-None-Match: *`, ends +120 s), and delete that initial version by exact version ID while the PUT is in progress | Record status (`200` vs `412 PreconditionFailed`) and whether a new version appears | Whether the orphan hazard is real for a create-only PUT | Behaviour under other timings |
| T6 | Repeat T1–T5 with data events on | One `PutObject` event per accepted request, with success or error code | Whether each accepted request leaves one outcome record; which time the event records (start or end) | A delivery bound under load |
| T7 | Measure delivery delay for T6 events (event time to first seen in the trail) | Record max and distribution | Observed delivery delay | A guaranteed delivery bound |

Repeat T3 and T4 three times each. A result that differs between runs is
recorded as such, not averaged away.

## 4. Settlement paths the evidence could support

The PM chooses one; this plan does not.

- **A. Verified upper bound.** Usable only if AWS documents a maximum duration
  for a PUT request, or a hard limit S3 enforces regardless of client rate,
  and T3/T4 agree with it. Gate: wait `t_exp` + bound + clock margin.
  If T3 completes at +900 s with no documented limit, this path fails.
- **B. Independent completion evidence.** CloudTrail data events on the
  staging bucket prefix during the window, plus T6/T7 evidence. For every
  in-scope key, every `PutObject` event with a request start before `t_exp`
  shows success or error. Still needs a delivery bound to show no record is
  missing; T7 gives only an observed value, so this path needs an approved
  margin over it.
- **C. Detect and repeat (needs a procedure change).** Keep the window gate,
  and add a late sweep: re-list each in-scope key after the largest T3
  completion delay plus margin, and treat any new version or marker as an
  unresolved entry for a corrected manifest. This detects late writes but does
  not prevent them, so it changes the current §3 step 5 rule and needs its own
  decision.

Unknown or mixed evidence keeps the window on hold.

## 5. Pass, fail and evidence record

- A test passes only on a definite result. Access denied, throttling or a
  client error is recorded as **NOT RUN** for that case, not as passed.
- Evidence goes to #229 and #146 with a #98 backlink and the current-week report link:
  pinned commit, test bucket stack ID (no account ID), commands with
  placeholders, sanitized results table, teardown record.
- The plan, its results and the chosen path need independent human review
  before procedure §3 step 5 is changed.

## 6. Decisions needed before any run

1. Approve the test bucket, signer, observer, deleter and teardown in §2.
2. Approve CloudTrail data events for the test bucket (T6–T7) and their cost.
3. Approve the T3 durations (longest 900 s after expiry).
4. After results: choose path A, B or C, or keep the window on hold.
