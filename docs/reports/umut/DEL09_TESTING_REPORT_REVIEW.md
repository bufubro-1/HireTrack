# HireTrack Software Testing Report
**CMPE331 | DEL-09 review package | Owner: Umut Ergin Kaya (@umuterginkaya)**

**Disposition: Draft for independent report review. Course submission and full-product acceptance remain pending.** [#76](https://github.com/bufubro-1/HireTrack/issues/76) stays open. [#105](https://github.com/bufubro-1/HireTrack/issues/105) is partial. [#106](https://github.com/bufubro-1/HireTrack/issues/106) is blocked at the cloud entry gate. Section 7 records the verified evidence and confirmed submission date.

## 1. Scope and source

This report covers the executable UC-01 through UC-08 evidence for [PR #123](https://github.com/bufubro-1/HireTrack/pull/123). The QA head is [dd18e9f](https://github.com/bufubro-1/HireTrack/commit/dd18e9f99fd2c7a0e3f57dad93a445f7fcc61618). The tested candidate is the [GitHub test merge feff0cc](https://github.com/bufubro-1/HireTrack/commit/feff0cc76ff6aa7277cd7726e0113e69c28a3e41), with parents `5cde0a1` (main) and `dd18e9f` (QA). Those identities describe the test candidate.

Fresh offline tests used Windows Python 3.14.0 and pytest 9.2.0. MongoDB/browser opt-ins and ambient S3 settings were cleared, with AWS instance metadata disabled. The targeted MongoDB run used Python 3.12 in an existing Docker runner and standalone MongoDB 7.0.48 with tmpfs, loopback access in a shared isolated network namespace and no published host ports. Both used synthetic test records. The task-owned MongoDB container was removed.

## 2. Execution results

| Check | Actual result | Evidence boundary |
| --- | --- | --- |
| Full backend pytest | **1,022 passed, 19 skipped**, exit 0 | 13 MongoDB opt-ins, one browser case and five missing-boto3 cases skipped. |
| Targeted candidate/UC-06 tests with MongoDB | **75 passed**, exit 0 | Standalone persistence, candidate access, guard and pagination assertions. |
| CI-selected Behave `@automated` | **52 passed, 2 skipped**, exit 0 | Includes all five UC-07 cases and the five re-enabled UC-06 cases. |
| Full Behave | **52 passed, 2 errors, 8 undefined steps**, exit 1 | The two outbound notification cases remain pending in #90. |
| Ruff | **PASS**, exit 0 | Backend syntax and undefined-name selection. |
| GitHub CI | **PASS**, attempt 2 | Backend selected tests and frontend's 125 tests, lint and build. Attempt 1 exposed an unhandled Axios 401 rejection. The passing rerun leaves the cause unverified. |

[GitHub CI attempt 2](https://github.com/bufubro-1/HireTrack/actions/runs/44294357996/attempts/2) and [prior head-specific QA evidence](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-6977241212). Hosted frontend and local backend results are separate runs.

<!-- page -->
## 3. Requirements and test design

The matrix links the primary executable evidence to the issue that owns its remaining acceptance boundary. The [detailed UC/FR/NFR map](https://github.com/bufubro-1/HireTrack/blob/dd18e9f99fd2c7a0e3f57dad93a445f7fcc61618/docs/reports/umut/DEL0902_ACCEPTANCE_COVERAGE.md) carries earlier case history. The statuses below apply to this checkpoint.

| Requirement | Executable evidence | Remaining acceptance boundary |
| --- | --- | --- |
| **UC-01** Requisitions (FR-01, FR-02, FR-16, FR-18) | `test_uc01_requisitions.py` and requisition BDD verify job operations and role denials. | Same-release browser journey and canonical audit (#89/#106). |
| **UC-02** Intake, upload and candidate own status (FR-03, FR-04, FR-05, FR-16, FR-18) | `test_uc02_applications.py`, storage tests and `test_del0902_candidate_mongodb.py` verify intake, validation, access scope, persistence and session expiry. | Real S3 exact-version upload, SES mailbox receipt and candidate browser journey (#106). |
| **UC-03** Advisory AI (FR-06, FR-07, FR-08, FR-10, FR-18) | Assessment requirements and AI/worker tests cover safe outputs, failure states and fencing. BDD asserts the name of a nonempty unmet gap. | Real provider and worker on an identified release (#98/#106). |
| **UC-04** Human transitions (FR-09, FR-10, FR-15, FR-16, FR-18) | `test_application_workflow.py`, UC-04 requirements and pipeline BDD cover the 25-pair matrix, human roles, replay and write conflicts. | Integrated recruiter/manager browser and canonical audit (#111/#89/#106). |
| **UC-05** Interviewers and scorecards (FR-12, FR-13, FR-14, FR-16, FR-18) | Workflow and scorecard BDD exercise assignment revocation, immutable versions and a real partial-draft submit request. | Browser retry, queue scoping, confirmed submission and reviewer display (#111/#173). |
| **UC-06** Scoped filters and pagination (FR-11, FR-16) | UC-06 requirements and BDD exercise positive filters, all pages, interviewer scope and returned-page administrator audit. | Same-release frontend/API journey after #138 and #63. |
| **UC-07** Role administration (FR-16, FR-17, FR-18) | `test_uc07_administration.py` and all five role-management BDD scenarios cover role and account boundaries. | Independent live administrator journey (#106). |
| **UC-08** Notifications (FR-15, FR-18) | `test_uc08_notifications.py` and BDD cover pending event creation and metadata privacy. | Actual outbound confidentiality and failure/retry, with SES acceptance separate from mailbox receipt (#90/#106). |

**Cross-cutting measures.** NFR-01 is evidenced by the backend/React stack and CI build. NFR-02/03/04 use validation, authentication and role/resource denial tests. NFR-05 uses synthetic data and minimized test/report output; project-wide scan evidence remains under #103. NFR-06 uses failure/replay, worker and persistence cases. NFR-07 uses requirement traceability plus independent local, BDD and CI execution counts. NFR-08/09 require measured quality/performance and identified deployment evidence. The tested paths preserve human authority for hiring transitions.

<!-- page -->
## 4. Findings, fixes and unresolved evidence

- **MongoDB isolation and persistence.** Both candidate test clients share a validated direct loopback URI. The fixture checks for a writable standalone topology before preparing indexes. The focused suite passes locally with real MongoDB; the topology guard is separately covered without a connection.
- **BDD sensitivity.** Incomplete scorecard testing now checks draft creation (`201`) and rejects the actual submit request (`422`). Earlier fault injection demonstrates that a draft returning `422` now fails the scenario. UC-03 asserts an unmet criterion. UC-06 kept its assertions and now runs through the actual CI tag expression.
- **Notification boundary.** The full run lists `Notification does not expose confidential AI information` and `Failed notification can be retried`. Both errors are from eight undefined steps. Efe owns #90 with runtime input from Emirhan. QA retests against the reviewed outbound implementation and keeps SES acceptance, mailbox receipt and ambiguous-send reconciliation distinct.
- **Frontend stability.** Attempt 2 passed after the first attempt's unhandled Axios 401 rejection. Preserve both attempts during review. Barkin owns frontend follow-up; Umut verifies the integrated browser path. The corrected evidence handoff for #169 was approved at `154cc03`.

### Metrics and course evidence

A separate DEL-09-02 run used the same `feff0cc` application source with only the new QA race test overlaid. The instrumented offline suite finished with **1,022 passed and 20 skipped**. The extra skip is the new real-MongoDB case. The isolated MongoDB selection passed **76 cases**. It exercised two API instances that read one candidate challenge before either exchange updated MongoDB. The test observed one successful exchange, one denial and a single persisted session. A non-atomic temporary test copy instead returned two successes and failed the assertion.

| Required evidence | Status | Owner or next evidence |
| --- | --- | --- |
| Backend executable-line observation | **94.85% (3,424 / 3,610)** across 32 Python modules in `backend/app`. The measure uses Python 3.14 line events and compiler line tables. | Branch and frontend code coverage remain unmeasured. |
| Performance | **Pending.** Metadata workload target: 10 concurrent users for five minutes, p95 at or below one second. | Emirhan supplies pinned k6 results and timing for AI separately under #103. |
| Security and penetration testing | **Pending.** Local RBAC, validation and privacy assertions are recorded. | Emirhan supplies the reviewed security results, findings and retests under #103. |
| Code quality | **Pending.** Ruff execution is recorded above. | Emirhan supplies the required SonarQube results under #103. [PM tool decision](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7015114970). |
| Cloud release acceptance | **Blocked.** Zero cloud cases executed. | Follow the current PM disposition on page 5. Emirhan supplies trusted HTTPS, immutable web/API/worker identities and synthetic access via the approved channel. |

[#103 quality evidence](https://github.com/bufubro-1/HireTrack/issues/103), [syllabus](https://github.com/bufubro-1/HireTrack/blob/5cde0a14a62be35a0e431472aa3ef148987d3ddb/docs/CMPE331/syllabus.md) and [#169 QA review](https://github.com/bufubro-1/HireTrack/pull/169#pullrequestreview-5955759097).

<!-- page -->
## 5. Reproduction and handoff

Run these commands from `backend/` in the archived test candidate. The targeted candidate/UC-06 command uses the separately opted-in standalone MongoDB environment. The other commands run with that opt-in unset.

```text
python -B -m pytest tests -q -rs --tb=short -p no:cacheprovider

python -B -m pytest tests/test_candidate_mongodb_guard.py \
  tests/test_del0902_candidate_mongodb.py \
  tests/test_del0902_candidate_mongodb_isolation.py \
  tests/requirements/test_uc06_application_list_pagination.py -q -rs -p no:cacheprovider

python -B -m behave tests/bdd/features --tags @automated \
  --format progress --no-snippets --logging-level ERROR
python -B -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR
python -B -m ruff check --no-cache --select E9,F63,F7,F82 app tests
```

### Earlier local post-review candidate

The local QA candidate adds AWS-isolated BDD setup, stored-notification privacy, audited requisition persistence and completed/low-confidence assessment assertions. Offline pytest: **1,025 passed and 20 skipped**. Selected BDD: **53 passed and two skipped**. Full BDD: **53 passed, two errors and eight undefined steps** under #90. Isolated MongoDB selection: **76 passed**. These local results are separate from the hosted CI runs shown on page 1.

### Review and delivery

- **Efe** owns independent report review and Learn submission by **29 November 2026 at 23:59 Europe/Istanbul**. Record the review in #76 and the sanitized receipt in #76 and Efe's corresponding weekly report. Record unavailable evidence as blocked, pending or not run. [PM report decision](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-7014483387).
- **Emirhan** links #103 results and the #106 release handoff or a dated blocker and target. **Umut** integrates available results and updates the independent acceptance record. The provisional cloud handoff is 23 November at 17:00 Istanbul, with independent execution 24–25 November subject to release readiness. [Cloud QA checkpoint](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7014544988).
- **Freeze and final release.** The 27 November regression needs Efe's frozen source SHA and archive identity. The 28-29 November deployed acceptance also needs immutable image identities and the #104 rollback rehearsal. The current candidate is a QA test merge.

[#106 cloud readiness](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-6977414199), [#107 freeze readiness](https://github.com/bufubro-1/HireTrack/issues/107#issuecomment-6977414611) and [#105 execution evidence](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-6977241212).

Prepared with Codex assistance under Umut's direction. Independent report approval and course submission receipt are pending.

<!-- page -->
## 6. Published review checkpoint

**18 November 2026.** The PR head at this checkpoint was `9e2bcfecb3618c0035e513e2ee6b0a54e88cb55a`. It integrated main `eebb2b6f6a5977b61623d8f619eed405118c5def`. Local tests ran on `13e39c35add7ab54666d4182b819adc14504c30d`. The published head added the Week 7 evidence after that test revision. GitHub CI evaluated merge preview `29b878ad0debfb9eb73fc2bd5193646a34fcc82c`. Both jobs passed on the first attempt and Efe's re-review was requested. [PR report](https://github.com/bufubro-1/HireTrack/pull/123#issuecomment-6980306054) and [CI run](https://github.com/bufubro-1/HireTrack/actions/runs/44315832540).

| Verification | Actual result | Scope and limitations |
| --- | --- | --- |
| Full backend pytest with MongoDB | **1,039 passed, six skipped** | Python 3.12 and standalone MongoDB 7.0.48 in a disposable network namespace, with synthetic data. One browser opt-in and five boto3 SDK cases were skipped. |
| Offline pytest and focused MongoDB | **1,025 passed, 20 skipped** offline. **76 passed** in the focused MongoDB run. | The focused selection covers candidate access, isolation and UC06 pagination. Two concurrent API exchanges created one session. |
| CI frontend and selected Behave | **125 frontend tests** plus lint and build. **53 BDD scenarios passed, two skipped.** | All five UC07 scenarios executed. Full local BDD produced **two errors and eight undefined steps** for outbound content and retry under #90. |
| DEL-09-04 committed assessment reads | **142 passed, zero skipped** on main `eebb2b6`. | Synthetic TestClient and mongomock. The separate history probe verified preservation during fault and retry recovery. |

The full standalone MongoDB run used the full pytest command on page 4 with `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017` inside the disposable container namespace and without host port mappings. The earlier **94.85%** executable-line observation remains tied to the separate instrumented run on page 3. [#105 evidence](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-6980331818) and [#126 exact commands](https://github.com/bufubro-1/HireTrack/issues/126#issuecomment-6980028005).

### Report and hosted acceptance disposition

At this checkpoint, **#105 was partial and #106 was on hold with zero hosted cases executed**. The PM approved conditional retention of staging, kept app and QA listeners inactive and set the next owner checkpoint for **20 November, 17:00 Istanbul**. The schedule used the earlier 22 November deadline at that time. The current handoff is recorded in section 7. [Historical PM staging decision](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-6979708719).

<!-- page -->
## 7. Verification and submission checkpoint — 19–20 November 2026

The verified main revision for these checks was [`0c15a0f`](https://github.com/bufubro-1/HireTrack/commit/0c15a0f50edbb093fc1bf00c37719efc1bf93ab2). The first three checks ran from the archived `backend/` tree on Windows Python 3.14, with live service opt-ins disabled, synthetic data and AWS instance metadata disabled.

| Check | Result |
| --- | --- |
| `python -B -m pytest tests -q -rs -p no:cacheprovider --tb=short` | 1,062 passed, 17 skipped, exit 0. Skips covered 11 MongoDB cases, one browser case and five boto3 SDK cases. |
| `python -B -m pytest tests/requirements/test_uc02_applications.py tests/test_resume_storage.py tests/test_s3_client.py tests/test_s3_runtime_wiring.py -q -rs --tb=short -p no:cacheprovider` | 180 passed, eight skipped, exit 0. This #69 selection covered the local upload and storage contract. |
| `python -B -m pytest tests/test_application_workflow.py tests/requirements/test_uc03_assessments.py tests/requirements/test_del0302_assessment_worker.py -q -rs --tb=short -p no:cacheprovider` | 142 passed, zero skipped, exit 0. This #126 selection covered the committed reader and worker on integrated main. |
| `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 python -B -m pytest tests -q -rs -p no:cacheprovider --tb=short` | 1,073 passed, six skipped, exit 0 on the same main revision. Eleven MongoDB cases ran. One browser case and five boto3 SDK cases were skipped. |

The MongoDB repeat used the existing `hiretrack-int-runner:local` Python
3.12 image and standalone MongoDB 7.0.48. Both containers shared an isolated
loopback namespace without host port mappings. The source was mounted
read-only, and the temporary database server used tmpfs. The run provides
real local database evidence for #69. Live browser and signed S3 upload
acceptance remain pending under #106.

The [candidate-access isolation finding](https://github.com/bufubro-1/HireTrack/pull/123#discussion_r4615870892) was reproduced with only a synthetic S3 region configured. Both affected UC-02 scenarios failed before API execution. [The published #123 correction at `732ff45`](https://github.com/bufubro-1/HireTrack/commit/732ff453c3488b8bae42872dbcd5535dffd63f4f) gives Behave explicit synthetic settings and extends the regression to the full `@automated` selection under three ambient configurations. The focused check returned 170 passed and seven skipped. The selected BDD run returned 53 passed and two skipped. The full BDD run returned 53 passed, two errors and eight undefined steps. The two #90 outbound content and retry cases still need acceptance coverage. [Current #123 checks and review](https://github.com/bufubro-1/HireTrack/pull/123/checks).

**20 November submission and hosted status.** The confirmed deadline is **29 November 2026 at 23:59 Europe/Istanbul**. Efe is the independent reviewer and Learn submitter. #103 k6, security and SonarQube evidence remains pending. Emirhan recorded the authorized staging host stop on 20 November at 13:38 Istanbul, and #101 has a proposed HTTPS origin. #106 is **NOT RUN, zero hosted cases**. The provisional 24–25 November verification requires the approved release handoff. Independent review and the Learn receipt remain pending. [PM report decision](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-7014483387) · [Updated syllabus](../../CMPE331/syllabus.md) · [Host stop](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7037424157) · [HTTPS proposal](https://github.com/bufubro-1/HireTrack/issues/101#issuecomment-7037897288) · [QA handoff](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7037979801).

**20 November DEL-09-04 evidence.** The #126 local committed-read evidence was reviewed for #189 and added to Efe's Week 7 report in merge `a8a908c`. The separate Windows rerun on `0c15a0f` passed 142 tests with zero skips. Hosted verification remains in #106. [Merged report entry](https://github.com/bufubro-1/HireTrack/pull/189) · [Command and independently recorded result](https://github.com/bufubro-1/HireTrack/pull/189#issuecomment-7037952349).

**20 November DEL-04 evidence.** The targeted workflow, filter and pagination suite returned 139 passes on the exact #111 merge archive `2f64087`. A separate independent two-session browser/API run passed eight checks on main `f200e7f`, which combines #111 and #193. It used Chromium, Vite, loopback FastAPI and isolated MongoDB 7.0.48, with synthetic accounts and records. Evidence covers dual-role navigation, mid-page revocation, revoked direct reads, private scorecards and write recovery. Efe's earlier browser run used PR head `4478db8`. [Independent #105 verification](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-7037707130) · [PM browser evidence](https://github.com/bufubro-1/HireTrack/pull/111#issuecomment-7017320640).

**20 November upload recovery.** A separate Chromium, loopback FastAPI and isolated MongoDB 7.0 run on the #194 merge `2beed3f` verified distinct terminal messages for expired upload grants and exhausted initiation attempts. Each case kept the original application reference, made no repeat initiation, PUT or completion request and stored one matching application. The isolated harness returned two passes and zero skips. [Independent #85 verification](https://github.com/bufubro-1/HireTrack/issues/85#issuecomment-7037624943) · [#91 handoff](https://github.com/bufubro-1/HireTrack/issues/91#issuecomment-7037629988).

**20 November UC-08 preparation.** A temporary integration of main `f200e7f` and #191 dispatcher head `39b81ca` exercised outbound confidentiality and retry with the new test-only changes and a fake SES client. The full Behave run and automated selection each returned 55 passes. Full Windows pytest in the temporary integration reported 1,363 passes, 49 skips and eight watchdog or Gemini transport failures reproduced on clean main. The final UC-08 rerun is pending on the exact merged dispatcher revision. Hosted SES and mailbox evidence remain in #106. [#105 evidence and commands](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-7037707130).

<!-- page -->
## 8. Integrated UC-08 verification and delivery status - 21 November 2026

The checked application source is [main `c557814`](https://github.com/bufubro-1/HireTrack/commit/c557814dfe28d3dc97ba1d7af815d56a82c5551a), which includes the [dispatcher merge `234ee16`](https://github.com/bufubro-1/HireTrack/pull/191). The test candidate is [`93365bb`](https://github.com/bufubro-1/HireTrack/commit/93365bb36561f9b9dbba344c22447771e334dfd7), submitted in [PR #206](https://github.com/bufubro-1/HireTrack/pull/206). The test-only change adds both previously undefined UC-08 scenarios to the automated selection.

The scenarios use a real recruiter transition, notification materializer, dispatcher and API projection with synthetic records and a fake SES client. They cover exclusion of private AI and transition data from the outbound request, throttling, the one-minute retry boundary, acceptance of the same event on retry and preservation of application state and transition history. SES acceptance in this test is simulated. Hosted provider and mailbox outcomes remain under #106.

| Check | Actual result |
| --- | --- |
| `python -B -m behave tests/bdd/features/notifications.feature --format progress --no-snippets --logging-level ERROR` on clean main | 4 passed, 2 scenario errors, 8 undefined steps, exit 1. |
| `python -B -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` on the test candidate | 55 scenarios and 204 steps passed, zero failures or skips, exit 0. |
| `python -B -m behave tests/bdd/features --tags @automated --format progress --no-snippets --logging-level ERROR` on the test candidate | 55 scenarios and 204 steps passed, zero failures or skips, exit 0. |
| `python -B -m pytest tests/test_status_notifications.py tests/requirements/test_uc08_notifications.py -q -rs --tb=short -p no:cacheprovider` | Windows Python 3.14, 20 passed and 2 local MongoDB opt-in skips, exit 0. |
| `python -B -m ruff check --no-cache --select E9,F63,F7,F82 tests/bdd/features/steps/acceptance_steps.py tests/candidate_access_support.py` and `git diff --check` | Both passed. |
| `corepack.cmd pnpm@11.28.5 install --frozen-lockfile`, `corepack.cmd pnpm@11.28.5 test`, `corepack.cmd pnpm@11.28.5 lint`, and `corepack.cmd pnpm@11.28.5 build` | Node 24.19.0 on Windows. Frozen install, lint and build passed. Vitest passed 164 tests in 14 files. |

### Local full backend rerun

Linux Python 3.12.16 and standalone MongoDB 7.0.48 used a private loopback namespace with no published ports. The runner mounted `93365bb` read-only and set `HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017`, `AWS_EC2_METADATA_DISABLED=true` and `PYTHONDONTWRITEBYTECODE=1`. In `backend/` it ran `python -B -m pytest tests -q -rs --tb=short -p no:cacheprovider`.

The initial runner invocation returned 1,397 passed, 26 failed and six skipped. The watchdog rejected running the test process as PID 1 in 25 cases. One loopback Gemini transport test timed out. A focused watchdog rerun with Docker `--init` passed all 40 cases. The full rerun with `--init` returned **1,423 passed, six skipped, zero failures**. The retained skips were one browser opt-in and five boto3 SDK cases in the local runner image. The GitHub MongoDB run below covered the SDK cases.

### GitHub CI on the exact test candidate

All four [PR #206 CI jobs](https://github.com/bufubro-1/HireTrack/actions/runs/44893118691) passed for `93365bb`. GitHub Actions ran `python -m pytest tests -q -rs` with 1,399 passed and 30 skipped offline, and 1,428 passed with one browser opt-in skipped in the isolated MongoDB job. The offline job also ran the CI Behave selection with 55 scenarios and 204 steps passed. The frontend test, lint and build job and infrastructure static checks passed.

### Remaining delivery evidence

| Gate | Status and accountable handoff |
| --- | --- |
| #105 UC-08 integration | Open pending Efe's independent review and merge of #206. [Evidence in #105](https://github.com/bufubro-1/HireTrack/issues/105#issuecomment-7061077647). |
| #103 performance, security and code quality | Pending. Emirhan supplies pinned k6, security and SonarQube results or records the blocker and expected delivery. [Evidence request](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7042423501). |
| #106 base staging | **BLOCKED / NOT RUN.** Zero hosted cases. Emirhan has approval to build images. QA needs the approved running release, exact image digests, trusted HTTPS and synthetic access. Target handoff is 23 November, 17:00 Istanbul, with a 24-25 November QA window subject to readiness. [QA entry checkpoint](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7061078085). |
| #107 freeze and release acceptance | **NOT RUN.** The 27 November regression needs the frozen source and archive from #77. The 28-29 November deployed acceptance also needs the matching release and #104 rollback evidence. [Pre-freeze checkpoint](https://github.com/bufubro-1/HireTrack/issues/107#issuecomment-7061078664). |
| #76 report review and submission | Efe's independent review and Learn receipt are pending. The confirmed submission deadline is **29 November 2026 at 23:59 Europe/Istanbul**. [PM decision](https://github.com/bufubro-1/HireTrack/issues/76#issuecomment-7014483387). |
