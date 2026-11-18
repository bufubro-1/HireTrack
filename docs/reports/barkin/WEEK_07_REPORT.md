# Barkın Yılmaz — Week 7 report

**Owner:** Barkın Yılmaz (`@magicontroll`)<br/>
**Period:** 16–22 November 2026<br/>
**Initial task plan and update:** 18 November 2026

**Branch baseline:** [PR #63](https://github.com/bufubro-1/HireTrack/pull/63) at `3ca4c8a`, reviewed against `main` at `61b1a27`. The branch already contained the [#138 pagination API](https://github.com/bufubro-1/HireTrack/pull/138).

## Plan before implementation

Verify the recruiter list and advisory assessment screens against the merged [#86 pagination contract](https://github.com/bufubro-1/HireTrack/issues/86). Under [#92](https://github.com/bufubro-1/HireTrack/issues/92), test page completeness, filter recovery, authorization and assessment states. Reconcile [PR #111](https://github.com/bufubro-1/HireTrack/pull/111) after the reviewed #63 merge.

## Dated progress and work delivered

**18 November.** [Source commit `756e8e5`](https://github.com/bufubro-1/HireTrack/commit/756e8e5d2aee2354df404eddc4584b9a4c15fe56) requires an explicit cursor on each application page, rejects repeated or malformed cursors and rows, and keeps the role and stage filters available during retryable errors. The list shows a retryable error if any page fails. The API schema and dependency manifests retain their existing contract and versions.

## Test and review evidence

| Command or check | Actual result on 18 November | Verification boundary |
| --- | --- | --- |
| `pnpm test` | PASS, 109 tests across 13 files | Includes cursor, filter recovery, malformed-row and PDF replacement regressions. |
| `pnpm lint` and `pnpm build` | PASS | Node 24.22.1 and pnpm 11.28.5 on Windows. |
| `python -m pytest tests/requirements/test_uc06_application_list_pagination.py tests/requirements/test_uc06_application_filters.py tests/requirements/test_uc03_assessments.py -q` | PASS, 34 tests | Python 3.14 and synthetic `mongomock` data. Starlette emitted one TestClient deprecation warning. |
| Headless Chrome against the live-mode build and local FastAPI | PASS | Recruiter and hiring manager reached 23 synthetic records. A combined filter reached 21 records across two pages. Empty and clear-filter flows, four assessment states, advisory labeling, and memory-only session behavior were exercised. Storage used `mongomock`. |
| `git diff --cached --check` | PASS | Scoped source commit. |

## Open work and review

- Efe’s independent review and explicit merge approval are pending on #63. Cloud acceptance and real MongoDB verification remain separate under [#106](https://github.com/bufubro-1/HireTrack/issues/106).
- #111 depends on the reviewed #63 merge. The assignment-scoped read contract needs Efe’s review before implementation.
- The dated last-successful assessment view under #92 depends on the reviewed [#100 result-and-run contract](https://github.com/bufubro-1/HireTrack/issues/100).

## 18 November re-review follow-up

[Efe's review](https://github.com/bufubro-1/HireTrack/pull/63#pullrequestreview-5954839208) confirmed the #138 integration and identified two remaining P2 issues under [#92](https://github.com/bufubro-1/HireTrack/issues/92). [Source commit `38d45ce`](https://github.com/bufubro-1/HireTrack/commit/38d45cee102dff795624f1557417c97984525fcc) renders validated application pages as they arrive and retries a failed cursor with the same filters. A forbidden continuation clears previously loaded rows. The authorized application detail loads independently of the assessment, with a panel-level retry for transient or malformed responses. An assessment `401` revokes the session.

| Command or check | Actual result | Verification boundary |
| --- | --- | --- |
| `pnpm test` | PASS, 119 tests across 13 files | Includes pending and failed continuations, filter changes during loading, assessment-only retries, and application and requisition access denials. |
| `pnpm lint` and `pnpm build` | PASS | Node 24.22.1 and pnpm 11.28.5 on Windows. |
| `python -m pytest tests/requirements/test_uc06_application_list_pagination.py tests/requirements/test_uc06_application_filters.py tests/requirements/test_uc03_assessments.py -q` | PASS, 34 tests | Python 3.14 with synthetic `mongomock` data and one Starlette TestClient deprecation warning. |
| Headless Chrome against the live-mode build and local FastAPI | PASS | A controlled `503` kept the first 20 filtered rows visible and retry reused the cursor. A separate assessment `503` kept candidate details available, and assessment retry restored the result. Real MongoDB and hosted acceptance remain pending. |
| `git diff --cached --check` | PASS | Scoped source commit. |

Independent human re-review and merge remain pending on #63.

## 18 November second re-review follow-up

[Efe's review of `c9b4bfd`](https://github.com/bufubro-1/HireTrack/pull/63#pullrequestreview-5955289029) confirmed the pagination and assessment recovery fixes and identified two remaining findings under [#92](https://github.com/bufubro-1/HireTrack/issues/92). [Source commit `fbcda0c`](https://github.com/bufubro-1/HireTrack/commit/fbcda0cb44a3907a0d4071809fae47d6775738a4) uses the authorized requisitions read for hiring-manager titles, including closed roles. Create and publish still require recruiter or administrator authority. Candidate detail validates the display fields and the requested ID before rendering or loading the assessment. Malformed detail responses can be retried.

| Command or check | Actual result | Verification boundary |
| --- | --- | --- |
| `pnpm test` | PASS, 125 tests across 13 files | Covers closed titles, blocked hiring-manager writes, malformed detail recovery, and uppercase ObjectId links. |
| `pnpm lint` and `pnpm build` | PASS | Node 24.22.1 and pnpm 11.28.5 on Windows. |
| `python -m pytest tests/test_recruitment_read.py tests/requirements/test_uc06_application_list_pagination.py tests/requirements/test_uc06_application_filters.py tests/requirements/test_uc03_assessments.py -q` | PASS, 46 tests | Python 3.14 with `mongomock`, including server-side denial of hiring-manager writes. One Starlette TestClient deprecation warning. |
| Headless Chrome against the live-mode build and local FastAPI | PASS | The hiring manager saw a closed title in the list, filter, and detail. A malformed detail response showed a retry and issued no assessment read before valid details arrived. Storage used synthetic `mongomock` fixtures. |
| `git diff --cached --check` | PASS | Scoped source commit. |

Independent human re-review, merge, and hosted acceptance remain pending.

## 18 November — Administrator browser and API verification (#96)

[PR #118](https://github.com/bufubro-1/HireTrack/pull/118) merged as `77bacedd01ea5b494e215ce6d1a70e3b13ead46b` after approval from Efe and Umut. The browser and API verification used the administrator screen and FastAPI source from `main` at `5cde0a14a62be35a0e431472aa3ef148987d3ddb`, with a loopback HTTP API and an isolated, synthetic `mongomock` database on Windows.

| Check | Result |
| --- | --- |
| Browser at `/staff/users` with the live API client | PASS. An administrator created a synthetic user, assigned a different role, and verified it after refreshing the directory. Removing administrator authority denied access on the same screen. A recruiter session did not display the administration link. |
| Direct HTTP requests as a non-administrator | PASS. Listing users and roles, creating a user, and updating user roles returned `403`. |
| `node node_modules/vitest/vitest.mjs run src/LiveUsers.test.tsx src/Staff.test.tsx --maxWorkers=1 --no-file-parallelism` on `cce0e2b` | PASS, 12 tests. Includes duplicate and invalid input, unavailable verification reads, expired session, and role refresh. |
| `python -B -m pytest -p no:cacheprovider tests/test_recruitment_read.py -q -k 'admin_user_and_role_management or wrong_password_expired_token' --tb=short` on `cce0e2b` | PASS, 2 tests, 10 deselected. One Starlette TestClient deprecation warning. |

This evidence supports closing [#96](https://github.com/bufubro-1/HireTrack/issues/96) for the frontend implementation and synthetic browser/API scope. Independent verification on the hosted release and real MongoDB remain under [#106](https://github.com/bufubro-1/HireTrack/issues/106).

## 18 November — DEL-04 workflow follow-up (#93, #94)

[PR #111](https://github.com/bufubro-1/HireTrack/pull/111) connects human-controlled pipeline changes, responsible manager and interviewer assignments, and versioned scorecards. It preserves the original operation ID and request after an uncertain assignment write. On replay, the client reads the current assignment and revision before allowing another edit. The API supplies current transition permission and checks current interviewer assignment for scorecard detail and history. Earlier review work on replay and superseded scorecards is recorded in [the PR history](https://github.com/bufubro-1/HireTrack/pull/111/commits).

On `cce0e2b`, local Windows checks passed 144 frontend tests with Vitest/jsdom and 153 selected backend tests using FastAPI TestClient and synthetic `mongomock` fixtures. On the later head `374cb32`, [both CI jobs passed](https://github.com/bufubro-1/HireTrack/actions/runs/44305491382). [Independent QA](https://github.com/bufubro-1/HireTrack/pull/111#pullrequestreview-5957404527) reported 130 backend passes and 46 frontend passes with two timeouts in the targeted combined run. The two timed-out tests passed when rerun separately. These results do not establish hosted acceptance.

### Pending browser and API checks

Run these with synthetic accounts on a pinned revision after the list contract in [#178](https://github.com/bufubro-1/HireTrack/pull/178) is integrated. Record the source SHA, environment, and observed HTTP outcomes under [#105](https://github.com/bufubro-1/HireTrack/issues/105).

- **Pipeline:** Verify a responsible hiring manager can move an application and an unrelated manager cannot. Confirm a stale revision is rejected and an uncertain response is retried with the same operation ID and body.
- **Assignments:** For both assignment forms, simulate a committed write with a lost response followed by a concurrent edit. Verify identical replay, a read of current assignments and revision, and preservation of the newer assignment.
- **Scorecards:** Verify a dual-role interviewer sees only their assignments across pages. Revoke an assignment between pages and confirm direct detail and scorecard reads are denied. Confirm submitted cards are read-only and recruiter reopening preserves the earlier version.

The dated assessment history under [#92](https://github.com/bufubro-1/HireTrack/issues/92) remains dependent on [#100](https://github.com/bufubro-1/HireTrack/issues/100). Actual S3 recovery and candidate email delivery remain pending on the integrated environment tracked in [#106](https://github.com/bufubro-1/HireTrack/issues/106).
