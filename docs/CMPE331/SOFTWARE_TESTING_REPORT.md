# HireTrack Software Testing Report

CMPE 331 · 24 November 2026 · Review draft

QA owner: Umut Ergin Kaya · Course coordination: Efe Emin Uzundemir · Quality and operations: Emirhan Sandal

## 1. Scope and method

This report covers UC-01 through UC-08 and the requirements in [HireTrack Requirements](../REQUIREMENTS.md). The application and automated test baseline is [`d4566d3`](https://github.com/bufubro-1/HireTrack/commit/d4566d300a6f09a7aec7e6b33749ea550c5363f2). The PM-led staging session used `9813023770e6bcc00445dfa365c38c44e26170d2`. Tests used synthetic records. The local and CI environments, deployed checks, and static analysis establish different parts of the evidence.

The [traceability matrix](../tests/coverage/TRACEABILITY_MATRIX.md) maps **8/8 use cases** and **18/18 functional requirements** to executed automated evidence, with a disposition for **9/9 non-functional requirements**. Those fractions count mapped IDs. The [code coverage report](../tests/coverage/CODE_COVERAGE.md) measures backend execution separately. Frontend code coverage was unmeasured.

## 2. Execution summary

| Evidence | Result |
|---|---|
| Pinned CI, backend offline | 1,906 passed, 42 skipped. |
| Pinned CI, standalone MongoDB | 1,947 passed, 1 skipped. The skip is the opt-in browser journey. |
| Local full Behave | 55 scenarios and 204 steps passed. Zero failed, skipped or undefined. The UC-07 tag selection ran all five administration scenarios. |
| Pinned CI, frontend and infrastructure | 187 frontend tests passed across 14 files. Lint and build passed. 38 infrastructure tests and 89 subtests passed. actionlint passed. |
| Local instrumented Linux backend | 95.22% statements and 88.46% branches across 48 modules. Pytest reported 1,905 passed, one failed, 42 skipped. |
| Local instrumented Windows backend | 95.03% statements and 88.13% branches across 48 modules. Pytest reported 1,862 passed, 21 failed, 65 skipped. |
| PM-led base staging, 23 November | 12 passing HTTP smoke checks and 16 browser checkpoints observed by Efe. |
| Local SonarQube | 76 files scanned. One blocker finding on a static bcrypt dummy digest. Mitigation and verification are documented. |
| Local performance dry run | 10 virtual users for five minutes, 8,463 requests, zero failures and 44.8 ms overall p95 on loopback. |

[Completed CI run](https://github.com/bufubro-1/HireTrack/actions/runs/45253869979) · [23 November staging results](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7113749343) · [Operator-confirmed shutdown](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7113857473)

## 3. Important tests and interpretation

### PDF validation and recovery · UC-02

The automated cases enforce file type and size, grant lifetime, and verification of uploaded bytes before processing. Failure cases preserve the application and stop a dead grant from being retried. The PM observed a synthetic application/PDF receipt and recruiter visibility on staging. Exact S3 object-version reads and hosted invalid/replacement/expiry cases remain open.

### Human decisions and interview scope · UC-03, UC-04 and UC-05

Automated cases cover invalid and unauthorized transitions, replay, scorecard completeness, immutable submissions, linked reopening and assignment-based access. Efe observed two allowed transitions, scorecard history and loss of interviewer access after revocation on staging. Direct authenticated replay and a save from a draft already open at revocation remain unverified on staging. AI outputs remain advisory. A human with the required role owns final decisions.

### Pagination and administration · UC-06 and UC-07

Combined filters and cursor tests use stable ordering and check resource scope across pages. The real MongoDB suite exercises integration behavior and the actual CI tag expression executes UC-07. Staging observed administrator read access to the synthetic staff roster. Live role mutations and combined-filter pagination remain open.

### Notifications and interrupted work · UC-08 and NFR-06

Notification fixtures exercise bounded retry, ambiguous acceptance, replay and candidate-safe output. The standalone MongoDB job includes tests for worker fencing, recovery and persisted-state behavior. Hosted mailbox delivery, the real AI provider and cloud fault/restart rehearsal were outside the approved staging window.

## 4. Non-functional evidence and current limits

The [non-functional results](../tests/non-func-tests/RESULTS.md) record automated authorization, input validation, privacy, deployment checks, MongoDB recovery and staging TLS. The 22 November smoke check captured an audit-read contract mismatch. [PR #224](https://github.com/bufubro-1/HireTrack/pull/224) merged the scoped read implementation. Live verification on an updated release remains pending.

The [SonarQube record](../tests/quality/SONARQUBE.md) gives the scan scope, findings and mitigation priorities. The [#103 assessment](https://github.com/bufubro-1/HireTrack/issues/103) remains open for approved hosted k6, separate AI timing and the assigned penetration/security review. Independent same-release acceptance remains under [#106](https://github.com/bufubro-1/HireTrack/issues/106).

## 5. Review and delivery

Course coordination tracks the test evidence under [#76](https://github.com/bufubro-1/HireTrack/issues/76). The course announcement sets **25 November 2026** for the review pull request and **29 November 2026 at 23:59 Europe/Istanbul** for the approved PDF on Learn. Efe coordinates the reviewer request to Yeşim and records the approved PDF submission.
