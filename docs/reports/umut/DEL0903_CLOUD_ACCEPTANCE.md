# DEL-09-03 - Integrated cloud acceptance checkpoint

## 24 November 2026 | Hosted staging k6, audit-route closure, browser checks, and SES IAM finding

Inside the authorized **14:35–16:05 UTC (17:35–19:05 Europe/Istanbul)** staging window ([#144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135646322)) operated by Emirhan (`@Emoli22`) on `main` `bb4903b` and `06bcc09`:

- **Hosted performance (`#103`, `NFR-08`):** Unmodified `deploy/k6/metadata.k6.js` (Grafana k6 `v2.4.0`, 10 VUs, 5 min) against `https://13.51.244.223` (`bb4903b`, Caddy HTTPS + MongoDB Atlas) exited **0** with **7,035 requests**, **0 failures (`0.00%`)**, **100% checks**, and **95.65 ms overall p95** (`health`: 95.06 ms, `jobs`: 95.81 ms, `job`: 95.72 ms — threshold `<= 1,000 ms`). Exported in [`k6-hosted-staging-summary.json`](../../tests/non-func-tests/k6-hosted-staging-summary.json).
- **Live TLS, header, and anonymous-401 smoke (`bb4903b`):** Confirmed `Let's Encrypt YE1` TLS (`notAfter=Nov 29 08:52:48 2026 GMT`), HTTP→HTTPS `301`, `HTTP/2 200` with `Server` header stripped (`header -Server`), and **8/8 anonymous protected routes returning `401`** — including `/v1/applications/.../audit-records` → **`401`**, closing the 22 November `404` contract gap live.
- **Browser workflow checkpoints (`#85`, `#89`, `#106`):** Verified invalid-file upload rejection without application loss followed by valid synthetic PDF upload, recruiter workflow transitions/filtering, **denial of a scorecard save from an already-open draft after interviewer revocation (`UC-05`)**, and persistent administrator role mutation (`UC-07`).
- **Bounded SES sandbox diagnostic (`#127`, `#90`, `#172`):** After deploying `06bcc09` (`#240`) and executing `#172` (`notification-sender.yml`), `POST /v1/candidate-access-requests` returned anti-enumeration `202` while container-level SES probing caught a real AWS SES Sandbox IAM `AccessDenied` on the recipient identity ARN (`notification-sender.yml` granted `Resource` only to the sender identity ARN). Candidate access was returned to fail-closed (`false`). **Update (25 November 2026):** The SES sandbox recipient-ARN IAM fix merged into `main` in [PR #247](https://github.com/bufubro-1/HireTrack/pull/247) (`703836c`); live staging re-verification and the Atlas `hiretrack.notification_events` runtime privilege decision remain tracked under `#90` / `#106`.

## 23 November 2026 | PM-led base-staging QA

Efe ran the authorized base-staging checks with Emirhan operating the host.
The operator recorded source `9813023770e6bcc00445dfa365c38c44e26170d2`, running
image digests, and enabled services in the [release handoff](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7112753033).

The [#106 execution record](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7113749343)
reports **12 passing HTTP smoke checks** and **16 passing browser checkpoints
observed by Efe**. The browser run covered a synthetic application/PDF receipt,
two human workflow transitions, interviewer assignment and observed access loss
after revocation, scorecard submission and version history, and an administrator
read. [The testing-report handoff](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-7113847519)
records the outcome and its limits.

Independent acceptance under #106 remains pending. Exact-version S3 inspection,
save from an already-open draft after confirmed revocation, direct authenticated
authorization and replay checks, and worker/AI, candidate access, canonical
audit, and SES scenarios remain **NOT RUN** for this window. The scoped audit
read implementation merged in [PR #224](https://github.com/bufubro-1/HireTrack/pull/224).
Live verification of that route on an updated release remains pending.

Emirhan [verified the EC2 host was stopped](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7113857473)
at **23:59:52 Europe/Istanbul** on 23 November, before the safety stop and the
verification deadline.

## 22 November 2026 | Base-staging smoke result and QA handoff

**Status:** Read-only live checks returned **20 PASS and 1 contract mismatch**.
The initial run was 13/13 at 21:43 Europe/Istanbul. The follow-up was 7/8 at
21:51. Independent same-release acceptance under [#106](https://github.com/bufubro-1/HireTrack/issues/106)
is open. The signed-upload journey and signed-in role cases remain **NOT RUN**
by QA. The target was `https://13.51.244.223/`. The operator recorded source SHA
`9813023770e6bcc00445dfa365c38c44e26170d2` and image identities under
[Gate 4a](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7083084232)
and [Gate 4b](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7083165289).
The HTTP responses did not independently attest to the running image identities.

| Checks | Count | Actual result |
|---|---:|---|
| HTTPS root and plain HTTP redirect | 2 | Root `200`, certificate verification result `0`, plain HTTP `301` to the same HTTPS origin |
| API health and public jobs | 3 | `/v1/health` returned `200`, `status=ok`, `database.status=connected`. The list and detail both returned `200` and agreed on the single published job. |
| SPA routes and JavaScript bundle | 4 | The job detail, apply and staff login paths returned the same `200` SPA HTML as the root. The first-party JavaScript bundle returned `200 application/javascript`. |
| Anonymous API requests | 4 | `/v1/auth/me`, `/v1/requisitions`, `/v1/applications`, and `/v1/users` returned `401 application/json`. |

The PowerShell run used default GET requests through
`curl.exe -sS --max-time 10 -w '\n%{http_code}|%{content_type}|%{ssl_verify_result}|%{redirect_url}\n' $url`
and status-only requests through
`curl.exe -sS --max-time 10 -o NUL -w '%{http_code}|%{content_type}' $url`.
The published list supplied the job ID for the detail and apply checks. Chrome
automation access was denied in this session, so UI rendering and interaction
remain **NOT RUN** by QA. The runs used read-only GET requests.

The follow-up used
`curl.exe -sS --max-time 10 -o NUL -w '%{http_code}|%{content_type}|%{ssl_verify_result}' $url`
and a synthetic all-zero ObjectId for resource routes. All eight responses were
JSON and passed TLS verification.

| Follow-up check | Expected | Actual |
|---|---|---|
| `/v1/jobs?limit=1` | `200` | `200` |
| `/v1/jobs?limit=0` | `422` | `422` |
| `/v1/jobs/<synthetic-id>` | `404` | `404` |
| Anonymous `/v1/roles`, application detail, assessment and notification-events | `401` on all four | `401` on all four |
| Anonymous `/v1/applications/<synthetic-id>/audit-records` | `401` per OpenAPI | `404` with `{"detail":"Not Found"}` on repeat |

The operator-recorded release source declares `audit-records` in OpenAPI and
has no matching backend route. The adjacent assessment route reached its
authentication check. This is an API contract/runtime coverage gap for
[#89](https://github.com/bufubro-1/HireTrack/issues/89). Canonical audit delivery
and authorized audit reads remain **NOT RUN**.

The [PM's separate browser observation](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7083646705)
recorded direct navigation and refresh on detail/apply routes, application creation
`201`, upload initiation `201`, S3 preflight `200`, signed PUT `200` and
completion `202` with synthetic data. The PM record documents the absence of
prospective Gate 4e approval before that execution. The operator separately
recorded the [CORS-only update](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7083481731).
The `202` establishes request acceptance. Exact-version storage verification and
AI processing were outside that observation.

### Team decisions and next evidence

| Owner or reviewer | Next action for discussion | Evidence to record |
|---|---|---|
| Efe | Confirm the authorized QA window, enabled base services and synthetic write scope. Confirm who reviews the QA evidence and who owns follow-up defects. | Record the decision on [#106](https://github.com/bufubro-1/HireTrack/issues/106) and coordinate the runtime window on [#144](https://github.com/bufubro-1/HireTrack/issues/144). |
| Emirhan | Hand off the running source SHA, web/API digests, enabled service flags and TLS/CORS evidence. Arrange synthetic-only access through the approved channel and coordinate exact-version S3 verification and the stop window. | Record sanitized runtime and storage evidence on [#144](https://github.com/bufubro-1/HireTrack/issues/144) and [#85](https://github.com/bufubro-1/HireTrack/issues/85), including the verified EC2 stop when due. |
| Barkın | Confirm the expected browser paths and help reproduce the job/apply flows, PDF success and recovery, and the signed-in screens on the pinned release. | Record browser, route and sanitized request/status evidence under [#91](https://github.com/bufubro-1/HireTrack/issues/91) and [#106](https://github.com/bufubro-1/HireTrack/issues/106). |
| Oğuzhan | Confirm the authorized transition, scorecard and role/resource-denial scenarios for QA. | Link the expected outcomes from [#71](https://github.com/bufubro-1/HireTrack/issues/71) to the executed results in [#106](https://github.com/bufubro-1/HireTrack/issues/106). |
| Kaan | Confirm the separately gated worker and AI assessment checks, including advisory-only output and failure/retry evidence. | Record results once enabled under [#98](https://github.com/bufubro-1/HireTrack/issues/98) and [#142](https://github.com/bufubro-1/HireTrack/issues/142). |
| Umut | After handoff, run the independent browser/API matrix on the same pinned release. Cover the requisition lifecycle, synthetic application and S3 round trip, role and resource denials with valid synthetic accounts, human workflow, scorecards, list filtering and administration in the authorized scope. | Record case outcomes and reproducible, sanitized evidence on [#106](https://github.com/bufubro-1/HireTrack/issues/106) and in the [testing report handoff #76](https://github.com/bufubro-1/HireTrack/issues/76). |

Worker, verified candidate access, canonical audit and SES live delivery have
separate runtime or acceptance gates. Keep those cases **NOT RUN** until the
applicable scope is enabled and exercised. Load testing and disruptive recovery
also need their approved windows. Record only synthetic, sanitized evidence and
retain human control over hiring decisions (FR-10). Keep credentials, mailbox
codes, signed URLs and candidate content out of the PR, Issues and captures.

## 15 November 2026 | Historical entry checkpoint

Date: 15 November 2026. Owner: Umut (`@umuterginkaya`).
Tracking: [#106](https://github.com/bufubro-1/HireTrack/issues/106), parent #76.
Requirements: UC-01 through UC-08; NFR-03 through NFR-08; AWS-03.
**Status: BLOCKED at environment identification; cloud acceptance UNVERIFIED.**

Owner update, 15 November: Umut confirms he is waiting for a teammate to supply
the environment handoff and will share the secret-free details in this task.
Resume cloud verification after that handoff; no readiness or approval is implied.

Subsequent owner clarification, 15 November: Barkin reports that the environment
is not ready. Umut instructed completion of local QA and the report. Those local
outputs are prepared and published through PR #123; cloud execution remains
deferred until a verified operator handoff is supplied. No cloud test was run.

## Fresh entry evidence

Read #106 and its existing 13 November handoff, #102's progress/runtime handoff,
the repository's deployment list and the latest status for every returned record.
Verified main reference: `0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`.

All six GitHub deployment records are dated 16-26 October. Each latest status
says success, but its environment URL is empty and its target is a GitHub CI job.
They identify neither a current browser-trusted EC2 origin nor matching
frontend/API/separate-worker artifacts. This does not prove that no deployment
exists outside these records. #102 still requests reviewed runtime/SES handoff.
No current verified cloud origin was available in the inspected sources.

**Actual cloud executions: zero.** PASS/FAIL/SKIP/PENDING suite counts are not
available; this is an entry blocker, not a passing or skipped cloud run.

## Required operator handoff

Emirhan (#75/#102), with Efe, Kaan and Barkin, supplies:

- Reviewed Stockholm (`eu-north-1`) browser-trusted HTTPS origin and same-origin
  API path, immutable frontend/API/worker source and image identities, readiness
  and the accepted rollback version.
- Safe synthetic staff/candidate access and verified SES demo recipients through
  an approved secure channel. Never put passwords, mailbox codes, tokens, signed
  URLs or recipient addresses in this report or GitHub evidence.
- Confirmed S3/provider/SES/runtime composition and startup/restart configuration.
- The permitted isolated fault-test window and scope before interruption tests.

## Execution matrix after handoff

| Group | Required observation | Current disposition |
|---|---|---|
| Release identity / TLS | Trusted certificate; same frontend/API/worker SHA; readiness and routing | BLOCKED before navigation |
| UC01/02/03 journey | New synthetic job/application, verified PDF, real worker/provider, advisory staff result; pin object/run/version identifiers without raw content | NOT RUN |
| UC04 human workflow | Authorized transitions and conflicts/replays; wrong role/resource denial; AI never initiates Offer/Rejected | NOT RUN |
| UC05 scorecards | Assigned four-criterion draft/submit, immutable history, reopen and reload; revoke assignment and deny submit | NOT RUN |
| UC06 list scope | Complete combined-filter pages and filter clearing; scope before pagination; audit returned pages | NOT RUN; also depends on #86/#138 |
| Candidate own status | Real mailbox receipt, exchange, exact safe-field allowlist, replay/expiry/five-attempt/cross-application denial and independent session expiry | NOT RUN |
| UC07 administration | Active/disabled account and role/resource denials with recorded human actions | NOT RUN |
| UC08 notifications | Distinguish SES acceptance from mailbox receipt; safe content, known rejection, retry budget and uncertain outcome reconciliation | NOT RUN; #90 runtime interface pending |
| Recovery / replacement | Invalid/replacement PDF, expired grants, provider failure and approved database/storage/worker interruption/restart | NOT RUN; operator window required |
| Performance / quality | Metadata p95 <= 1s with 10 users for 5 minutes; separate AI timing; current security and Sonar evidence | NOT RUN; #103 |

For each executed row record exact SHA/environment, sanitized commands, actual
counts, first failing boundary, defect owner and independent human review link.
Do not silently replace service proof with a mock or weaken failing assertions.
Use the same candidate/run identifiers throughout the positive journey while
excluding personal data and credentials from retained evidence.

## Local evidence is separate

The [testing-report draft](DEL09_TESTING_REPORT.md) records fresh local MongoDB
and browser results on a composed source candidate. It is useful preparation;
localhost HTTP, an explicit storage double and synthetic data do not establish
cloud TLS, real S3, SES mailbox receipt or a real AI provider. Those results do
not close #106. Existing Issue checkboxes and historical acceptance remain unchanged.

## Issue comment draft

15 November entry check remains BLOCKED: all six inspected GitHub deployment
records have empty environment URLs and October SHAs; no verified current
frontend/API/worker cloud origin is identified. Please provide the reviewed,
secret-free #75/#102 handoff above. No cloud case was executed and no acceptance
is claimed. Fresh local test evidence is recorded separately in the testing-report
draft. Preserve the 19-20 November live-acceptance target and the 22 November
testing-report deadline. Do not provision/deploy or run disruptive tests as a
workaround for missing handoff. GitHub publication requires separate authorization.
