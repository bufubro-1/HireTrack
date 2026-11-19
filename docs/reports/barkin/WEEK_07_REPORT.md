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

## 19 November — PR #111 recovery corrections (#93, #94)

Authorized local integration: fetched origin and merged verified main `4ce8612` into the existing workflow branch as `32500b5`. The pre-existing template content and individual contribution report were preserved. The corrections below remain uncommitted on that merge; no push, PR update, main merge or deployment was performed.

The [current PM findings](https://github.com/bufubro-1/HireTrack/pull/111#discussion_r4619705131) concern UC-04/05/06, FR-09–14/16 and NFR-04/07. Candidate refresh now preserves uncertain requests and confirmed receipts awaiting reads. Uncertain reopening blocks another card and retains a dedicated exact-request retry even after a fresh list makes the card ineligible for a new operation. Terminal Offer/Rejected transitions retain confirmation recovery. Confirmed draft/submission receipts require read recovery before editing; conflict/validation recovery reloads current authorized state. Assignment conflicts invalidate the editable revision. A changed stage is displayed as a changed stage rather than incomplete criteria.

Scorecard responses add `can_reopen` for legacy and versioned cards. It requires recruiter review scope, Technical Interview, a current interviewer assignment and an unsuperseded submitted version. The UI fails closed when this capability is absent. Submitted history and private-draft visibility retain their existing boundaries. OpenAPI and TypeScript describe the additive field. No dependency, deployment setting or server write authorization was changed by these corrections. AI remains advisory; transition tests simulate explicit human actions.

### Fresh checks and limits

Windows, Node 24.22.3, Python 3.14.3 using the existing adjacent PR #63 virtualenv with this checkout's source. No packages were installed. The virtualenv tests required the approved execution environment because the regular sandbox could not launch it correctly.

- From `frontend/`, `node node_modules/vitest/vitest.mjs run --maxWorkers=1 --no-file-parallelism --no-cache`: **151 passed in 14 files**, before the final terminal-transition retry addition.
- After that addition, `node node_modules/vitest/vitest.mjs run src/LiveApplications.test.tsx src/LiveInterviews.test.tsx --maxWorkers=1 --no-file-parallelism --no-cache`: **57 passed**.
- Final source: `node node_modules/eslint/bin/eslint.js .`, `node node_modules/typescript/bin/tsc -b` and `node node_modules/vite/bin/vite.js build`: **PASS**.
- From `backend/`, using `C:/HireTrackV1/HireTrack-pr63/backend/.venv/Scripts/python.exe`: `python -B -m pytest tests/test_application_workflow.py tests/requirements/test_uc06_application_list_pagination.py tests/requirements/test_uc06_application_filters.py -q -rs -p no:cacheprovider --tb=short`: **139 passed**, one existing Starlette/httpx deprecation warning. Includes three new capability cases: revocation, stage change and supersession.
- Same interpreter: `python -B -m ruff check --no-cache --select E9,F63,F7,F82 app/interview_workflow.py tests/test_application_workflow.py`: **PASS**.
- Regression proof: observed the original four frontend failures, both terminal-state failures and three missing-capability failures before their fixes. Removing the two assignment-conflict guards made both corresponding tests fail; restoring the guards passed.
- Real Chrome, Vite and FastAPI over loopback, with two isolated authenticated browser contexts: **PASS**. Lost committed transition response, another session's stage change, refresh and identical replay; lost committed Reopen response, superseded-list refresh and identical replay; assignment revocation denying the open dual-role editor while recruiter submitted history remains and Reopen disappears. The temporary harness uses synthetic mongomock and in-memory storage. Its clean passing run preceded only the final terminal-transition retry addition, which has separate component regressions above.
- Separate read-only agent review found the terminal-state recovery gap. Two tests reproduced it; the follow-up found no further concrete blocker. Agent review supplements human review only.

The browser harness remains outside the repository in the task's local verification directory. Initial harness-only failures involved an incomplete job fixture, a navigation race and stale interception callbacks; these were corrected before the clean passing run. No real MongoDB, hosted release, S3, SES or provider acceptance was tested.

### Handoff

After separately authorized commit/publication, pin the corrected source and attach checks and browser evidence to [#105](https://github.com/bufubro-1/HireTrack/issues/105), then request Efe/Umut re-review on [#111](https://github.com/bufubro-1/HireTrack/pull/111). No issue checkbox or review thread was changed. Hosted/persistence acceptance remains under [#106](https://github.com/bufubro-1/HireTrack/issues/106); dated last-successful/newer-run UI remains separate under #92/#100.

### 19 November — commit and re-review preparation

The user subsequently authorized continuing with commit/push and the review handoff. Before committing, the complete frontend command above passed **153 tests in 14 files on final source**, including both terminal-transition recovery cases. ESLint, TypeScript and Vite production build passed again. The selected backend command passed **139 tests** again with the same single deprecation warning; Ruff and `git diff --check` passed. These fresh results supersede the narrower final-source test boundary in the earlier snapshot. Browser evidence remains the separately described synthetic run; no additional hosted acceptance is implied. The scoped correction will be published for #111 re-review, with source and check links attached to #105. Human review and merge authorization remain separate.

## 19 November — assigned-interview navigation follow-up (#92/#105)

The [independent QA navigation finding](https://github.com/bufubro-1/HireTrack/issues/92#issuecomment-7012236493) identifies a dual-role user landing in the recruitment workspace without a menu link to assigned interviews. With task-specific authorization, created `fix/92-assigned-interview-navigation` from freshly fetched `origin/main` at `4b8b118`. The approved #111 branch remains separate.

`frontend/src/Staff.tsx` now displays `/interviews` in the recruitment navigation only when the current user has the interviewer role. It reuses the existing EN/TR assigned-interview label. Navigation preserves the existing session; route gates and server authorization remain authoritative. No backend, API, dependency or deployment change is part of this task. AI and hiring decisions are unchanged.

Test-first evidence: both EN/TR dual-role navigation cases and the live-mode navigation case failed on the absent link before implementation. After the fix, from `frontend/`, `node node_modules/vitest/vitest.mjs run src/Staff.test.tsx src/LiveRequisitions.test.tsx --maxWorkers=1 --no-file-parallelism --no-cache` passed **24 tests across two files**. This includes link absence for recruiter, hiring-manager and administrator users without the interviewer role, and ordinary link-click navigation with the same authenticated session. Tests use jsdom and mocked Axios; this is not a fresh real-browser/API acceptance run.

This main baseline still has the live interview placeholder; the live assigned queue and scorecard implementation remains in #111. Verify the normal sign-in/menu/assigned-queue journey on the combined reviewed release under #105 before claiming integrated or hosted acceptance. The pre-existing PR template and individual contribution report changes are preserved outside this task's scope. Commit, push, new PR and merge require their applicable task-specific authorization; no remote changes were made for this follow-up.

Additional final checks from `frontend/`: `node node_modules/eslint/bin/eslint.js .`, `node node_modules/typescript/bin/tsc -b` and `node node_modules/vite/bin/vite.js build` all passed. `git diff --check` passed (existing line-ending warnings only).

Publication authorization was subsequently provided for this follow-up. The scoped commit/PR will contain only Staff navigation, its two test files and this evidence; the pre-existing template and contribution-report changes remain excluded. Independent PM review and integrated #105 verification remain required before acceptance.

## 19 November — terminal upload-initiation states (#85/#91)

Owner: Barkın. Authorized implementation on `fix/85-terminal-upload-initiation`, created from freshly fetched `origin/main` at `4b8b118`. This implements the [PM v1 disposition](https://github.com/bufubro-1/HireTrack/issues/85#issuecomment-7014471581) following the [independent browser/API finding](https://github.com/bufubro-1/HireTrack/issues/85#issuecomment-7012191491). Requirements: UC-02, FR-03/04 and NFR-02/04/07.

The client now classifies `401` and `429` specifically at resume-upload initiation as expired upload session and exhausted upload attempts. The form enters a terminal stopped state, preserves/displays the existing application reference and permits the existing memory-only status-form handoff. It removes upload/retry/edit controls, clears the unusable grant and contact/file state, and gives distinct EN/TR guidance for status lookup or recruiting follow-up. It does not claim resume receipt or automatically create another application. A deliberately new application after leaving this page remains an explicit user action.

The backend contract, 30-minute grant and three-intent limit are unchanged; no refresh endpoint, dependency or deployment setting was added. Completion `401` remains retryable through a renewed target. PUT `403` renewal, lost-response `412` verification, `422` PDF replacement and transient completion retries retain their existing behavior. Tokens/grants remain memory-only; no raw server diagnostics are rendered. AI and human hiring authority are unaffected.

### Verification

Windows, Node 24.22.3, existing dependencies. From `frontend/`:

- Before implementation, the two initiation classification tests and the two terminal UI cases failed as expected (all still produced generic upload failures). The completion `429` negative control passed.
- `node node_modules/vitest/vitest.mjs run src/applications.test.ts src/LiveApplication.test.tsx --maxWorkers=1 --no-file-parallelism --no-cache`: **26 passed**. Tests cover distinct `401`/`429` messages in EN/TR, retained reference, no retry or success claim, no additional application/PUT, no browser-storage writes, and status-link handoff. Existing completion-expiry, replacement and storage-recovery tests also passed.
- `node node_modules/vitest/vitest.mjs run --maxWorkers=1 --no-file-parallelism --no-cache`: **130 passed across 13 files**.
- Separate read-only agent review of the five implementation/test files reported no actionable findings; it did not execute tests and does not replace independent human review.

These are Vitest/jsdom tests with mocked Axios, not a fresh actual-browser, real-S3 or hosted acceptance run. After separately authorized publication, link the corrected SHA in #85/#91 for Umut to verify distinct terminal messages, no dead-grant replay, visible reference and one stored application through the actual browser/API path. Hosted acceptance remains blocked separately under #106. The pre-existing PR template and individual contribution-report changes remain outside this task. No commit, push, PR update, acceptance checkbox or remote issue change was made during implementation.

Final source checks also passed: `node node_modules/eslint/bin/eslint.js .`, `node node_modules/typescript/bin/tsc -b`, `node node_modules/vite/bin/vite.js build`, and `git diff --check` (existing line-ending warnings only).

Publication was subsequently authorized for this task: scoped commit/push, a separate PR with the PM as reviewer, and evidence updates in #85/#91. Existing acceptance checkboxes and issue states remain unchanged; publication does not establish independent browser/API or hosted acceptance.
