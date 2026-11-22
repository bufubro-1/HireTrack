# AWS-02 — Emirhan Upload, Secret, and Worker Review

**Tracking:** AWS-02; AWS-SHARED-02/04/05/06/08; W5-E04/05<br/>
**Technical review owner:** Emirhan Sandal (`Emoli22`)<br/>
**API/data:** Efe · **PDF/AI:** Kaan · **Client:** Barkın · **QA:** Umut<br/>
**Status:** Review/decision package; this document does not provision infrastructure or grant live acceptance.

The user requested that AWS-dependent topics be presented to Emirhan in a separate PR.
This narrowly scoped package proceeds in coordination with [shared decision PR #55](https://github.com/bufubro-1/HireTrack/pull/55);
it does not re-request approval for all team decisions in that PR.
The code input is [W5 draft PR #57](https://github.com/bufubro-1/HireTrack/pull/57),
and the deployment input is [Emirhan's PR #54](https://github.com/bufubro-1/HireTrack/pull/54).
**9 November 2026 static review baseline:** PR #57
`aa0401a9602f96b2e9bcbd3ebf1c14709052df59`. The current behavior described below
belongs to this commit; subsequent implementation and live test results are recorded separately.
The canonical schedule is the [project plan](../PROJECT_PLAN.md), and the provider/acceptance baseline
is the [AWS transition record](AWS_TRANSITION.md).

## Current Behavior to Review

- W5 intake returns `503` in an unconfigured environment. `S3ResumeStore` requires an
  injected SDK client; the SDK dependency and production composition root have not yet
  been selected/enabled.
- Draft PUT signs `Content-Type`, `If-None-Match: *`, and
  `x-amz-checksum-sha256`. The API input is hex SHA-256 while the signed header is
  Base64; the client forwards all returned headers.
- Completion verifies MIME, size, PDF signature, and SHA-256 from the exact object version.
  Metadata and the single logical extraction job are written atomically to the same Mongo
  document; an invalid file is never bound.
- The worker claims durable work with an approved timeout/attempt limit. On interruption,
  the same run can be recomputed. The result write filter checks `lease_id` and
  `processing` status; `lease_expires_at` is not checked.
  Once another worker takes over and the lease ID changes, the old worker cannot write;
  if the lease has expired but no takeover has occurred yet, the old worker can still write.
  The web process does not start a worker; durability for a Lambda lifecycle has not yet
  been proven live.
- Raw PDF/text, tokens, and signed URLs are never written to logs/audit records.
  Object references of previous upload intents are retained for cleanup tracking.
- On an invalid PDF completion, the rejected exact S3 version is deleted immediately.
  If no current object remains under the same key, a still-valid conditional PUT URL could
  be reused. Once an intent is `rejected`, completion is refused; however, this behavior
  alone does not prevent S3 replay or orphan object creation.

These points describe the behavior of the code proposal; they do not mean the bucket/IAM
or worker has been provisioned in AWS.

## Decisions and Evidence Expected from Emirhan

| Topic | Concrete review / response | Other required participation |
|---|---|---|
| AWS-SHARED-02 — Atlas | Lambda/API → Atlas network path, TLS, and secret injection; scoped DB user; index preparation/runtime privilege separation. A global allowlist will not be assumed. | Efe data/API; Umut negative access |
| AWS-SHARED-04 — object security | Private/versioned bucket, conditional PUT enforcement, and reading by exact VersionId. Per the replay decision proposal below: deletion timing of rejected versions, PUT URL expiry recording, and orphan version cleanup; boundaries of runtime/deploy identities. | Efe API; Kaan extraction from exact object; Umut replay/cleanup |
| AWS-SHARED-04 — TTL/abuse | Justified values and renewal behavior for `APPLICATION_UPLOAD_SECRET_TTL_SECONDS`, `RESUME_UPLOAD_URL_TTL_SECONDS`, `RESUME_COMPLETION_TTL_SECONDS`, and `RESUME_UPLOAD_MAX_ATTEMPTS`. Public application/gateway abuse limits will be determined separately. | Efe product/API; Umut expiry/tamper/retry |
| AWS-SHARED-04 — client/CORS | API origin and two credential headers; all signed headers on S3 PUT; retry behavior after expired URL and lost PUT response. | Barkın; Efe; Umut browser acceptance |
| AWS-SHARED-05 — retention | Per-data-type retention period, deletion owner, and verification for PDF/all versions, abandoned intent objects, metadata, attempt/audit records, and access logs. This document assigns no default retention period. | Efe, Kaan, data owner; Umut deletion evidence |
| AWS-SHARED-06 — worker | Runtime/trigger, timeout, lease, and retry values; decision on the lease expiration policy below and result-write tests before/after takeover; ensuring no lost job or second logical run on shutdown/restart. Choice and cost will be recorded explicitly. | Kaan design; Efe data/API; Umut interruption |
| SDK/deploy | Signer SDK/version and lockfile proposal, controlled runtime composition, ensuring secrets never reach frontend/logs, deploy and rollback record of selected SHA. | Efe/Kaan; Barkın; Umut |
| AWS-SHARED-08 — capacity/schedule | Budget/alert proposal, remaining AWS-01 items, and impact on the 13 November AWS-02 interim delivery. Free tier/credit statement does not count as budget approval. | Efe coordination; relevant owners |

**Response format:** decision ID; selected value/approach and rationale;
affected API/code/infrastructure; owner/date; input from other required owners;
decision/review/test link. Emirhan's technical opinion on a row does not substitute
for acceptance by the other decision owners.

## PR #58 Review Fix — 9 November 2026

This section presents two decisions for review; it is not a statement of shared approval
or implemented behavior in #57. **Target:** Before AWS-02 live acceptance, 13 November.
Source requirements: FR-04/05/18, NFR-04/05/06.

### AWS-SHARED-06 — Result Write with an Expired Lease

[Review comment](https://github.com/bufubro-1/HireTrack/pull/58#discussion_r4515050055).
The current #57 `backend/app/resume_processing.py` result write filter does not check
lease expiration. Protection after takeover does not imply protection after expiration
prior to takeover.

**Decision proposal:** Even if another worker has not taken over, an expired lease cannot
write results. The atomic result write filter must enforce `lease_expires_at > now` at
write time alongside application ID, valid lease ID, and `processing` status; equality
counts as expired. A rejected write does not alter the application, result, audit, or
attempt history. Within existing lease/retry bounds, the job remains recoverable under
the same logical run.

**Rationale / alternative:** Blocking stale writes only upon takeover is the current
behavior; it does not enforce the lease duration as a true write boundary.
That alternative could only be selected through a justified decision by the owners and
corresponding contract/test coverage. The proposed strict expiration check is not yet
considered implemented.
**Decision/implementation:** Kaan design, Efe data/API; Emirhan runtime/clock and
cost review; Umut testing. Numerical lease/retry values remain open.

| Acceptance case | Synthetic setup and action | Expected outcome under proposed policy | Static status at #57 baseline |
|---|---|---|---|
| LEASE-01 — expiry before takeover | Start job with Worker A's lease; advance controlled clock to exact expiry and, in a separate case, past expiry; finish A without running B. | `committed=false` at both boundaries; resume outcome/audit/attempt history unchanged, application preserved; subsequent recovery possible under the same run. | No expiration filter; A's write is possible. Implementation/test gap. |
| LEASE-02 — stale result after takeover | Hold A; after expiry, let B claim the same job with a new lease ID; then finish A, and complete B within its own lease. | A gets `committed=false`; B's lease/state is preserved; only B writes a result, logical run ID is unchanged. | Lease ID/state filter exists; updated local test and live evidence still required separately. |

A normal result write with a valid lease before expiration is also run as a positive
check. Local testing is performed with a controlled clock and concurrency barrier;
live worker interruption/takeover evidence is recorded separately for the same source SHA.

### AWS-SHARED-04/05 — Rejected S3 Version and PUT Replay

[Review comment](https://github.com/bufubro-1/HireTrack/pull/58#discussion_r4515050071).
The [S3 conditional writes documentation](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
explains that `If-None-Match: *` is evaluated against the current object version;
if the key is empty or the current version is a delete marker, a write may succeed.
The [Presigned URL documentation](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
states that a URL can be reused throughout its validity period. Therefore, immediate
deletion by exact VersionId alone is not replay protection.

**Decision proposal:** A rejected intent is permanently marked terminal; while the PUT
URL remains valid, no version deletion or delete-marker creation is performed that would
make the key writable again. The rejected current version remains in the private bucket;
it is never bound to completion or handed to the worker. The actual expiry of the last
signed PUT is stored in a durable cleanup record; the completion token expiry is not used
as a substitute for this timestamp. Exact version cleanup is performed only after the
completion of any PUTs started before expiration and concurrent cleanup/replay risks are
addressed; an equivalent early-deletion measure may be chosen only if proven to block writes.
Lifecycle rules must also preserve this grace boundary.

**Implementation gap / follow-up:** #57 returns PUT expiry in the response but does not
persistently store it in the intent, and it deletes the rejected version immediately.
Safely persisting terminal state before deletion, a minimal cleanup record containing
key/VersionId/expiry, retry/repeat handling, and orphan version scanning require separate
implementation/testing. Signed URLs, tokens, PDFs, or candidate content are never included
in cleanup/log evidence.
**Decision:** Efe API/data and Emirhan storage/security; Kaan extraction boundary,
Umut negative acceptance, and data-owner retention review. Numerical bounds for retention,
cleanup schedule, and in-flight PUTs await approval.

| Acceptance case | Synthetic setup and action | Expected outcome / evidence |
|---|---|---|
| REPLAY-01 — replay while URL is valid | Upload a synthetic object whose signed checksum matches but whose PDF signature is invalid, reject it via completion; repeat PUT with the same URL/headers/body. | With the proposed retained current version, conditional PUT returns `412`. The old immediate-delete behavior is also run as a regression case: even if a re-PUT succeeds, the terminal intent rejects completion; no resume link is established and no worker claim/run is created. The application is preserved. |
| REPLAY-02 — expiry and orphan cleanup | Track all versions of a rejected/abandoned key; also exercise a race between cleanup and a PUT started at the expiry boundary. Re-run cleanup once the URL is invalid and in-flight writes are settled. | After expiry, a new PUT is rejected; all target versions, including orphan versions left by replay, are cleaned up according to the approved policy. Deletion is verified via version listing, and repeating cleanup is idempotent. At no stage is a resume link or worker job created. |

**Evidence distinction:** The cases above are **PENDING**. No local runtime test or live
AWS test was executed in this documentation revision. Implementation changes and synthetic
local tests in #57 will be recorded separately with their own commits/commands/results;
real versioned bucket/IAM and worker tests will be recorded separately with their
environment/SHA/commands/results. Documentation checks do not mark these acceptance cases
as PASS. Decision, implementation, and live acceptance evidence will be linked to PR #58
and the respective owners' current weekly reports; the AWS-02 gate remains open.

## Synthetic Scenarios for Live Acceptance

1. API/frontend at the same source SHA; TLS, SPA routing, and CORS;
   `ok/connected` for `/v1/health`.
2. Valid PDF flow: application → initiation → signed PUT → completion →
   extraction from the verified version.
3. Missing/expired/tampered and cross-application grant; private object
   access denial; overwrite, MIME/signature/byte/checksum mismatch.
4. Lost PUT response, conditional write `412`, expired URL,
   duplicate/concurrent completion: verification and single logical run.
5. Storage/DB/worker interruption and restart; preservation of application,
   visible safe error, lease/attempt limit; stale worker write policy before/after
   takeover verified separately via LEASE-01 and LEASE-02.
6. Cleanup of rejected and abandoned objects and all versions according to the
   approved policy; valid URL replay, application/worker isolation, and orphan
   version deletion via REPLAY-01 and REPLAY-02; log inspection confirming no
   leaked secrets or candidate content.

Environment/SHA, exact command, and actual PASS/FAIL/SKIP result are recorded.
Local mock tests do not substitute for these live scenarios.

## Acceptance Boundary of This PR

Recording Emirhan's technical recommendations and remaining blockers for the relevant
topics, and leaving owner/date/evidence placeholders for required shared decisions.
W5-E04/05 or AWS-01/02 are not closed until decisions and live results arrive.
Code, dependency lockfile, CI, resource, deployment, traffic, or data
changes are out of scope for this documentation PR.
