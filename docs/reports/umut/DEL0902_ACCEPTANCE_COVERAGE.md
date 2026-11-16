# DEL-09-02 — Acceptance coverage and unresolved gaps

**Final 16 November publication checkpoint:** Published source `03db9f0` includes
concurrent isolation commit `c068a20`. Fresh complete pytest: **848 passed / 14
skipped**, exit 0; backend and frontend GitHub CI run 43879139492 both SUCCESS.
Earlier 830-pass subset and the working-tree failure below are historical;
the concurrent isolation test/report were included in publication. See the
[complete corrected evidence](UC06_QA_ALIGNMENT_2026-11-16.md). Human review,
full BDD and independent acceptance gates remain open.


**16 November 2026 current correction:** See [UC-06 QA alignment and fresh checks](UC06_QA_ALIGNMENT_2026-11-16.md). The obsolete recruiter job-limit scenario is explicitly replaced by executed organization-wide reads and separate interviewer denials. The initial working-tree pytest had one failure; corrected-commit pytest now has 830 passed / 14 skipped; full BDD retains five failures and eight notification undefined steps. Earlier dated counts and OPEN proposals below are historical, not current passing evidence. No acceptance is implied.


**Date:** 13 November 2026 · **Owner:** Umut (`@umuterginkaya`)<br/>
**Tracking:** [#105](https://github.com/bufubro-1/HireTrack/issues/105), parent #76<br/>
**Status:** PARTIAL; not ready for full-product acceptance or issue closure.

## Source and environment

Verified main baseline: `a6dc0c6365a09fb2736b0ecafc69196f4d704331`.
PR #64 was merged as `bc35846efceba626b73c33e2fe79dace3a900f67` on
13 November 2026. Work is isolated on `feature/105-acceptance-coverage`.
Results below use that baseline plus the uncommitted #105 test changes.
No production code, API contract, dependency, CI configuration or existing
PR-template edit was changed. Test fixtures are synthetic; HTTP tests use real
application routing and signed identities with mongomock/in-memory storage.
They do not establish independent human review or live-service acceptance.

Local environment: Windows, CPython 3.14.0 (64-bit), pytest 9.2.0, Behave 1.3.3.
Reused interpreter: `C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe`.
No dependency installation was performed. Local frontend dependencies and pnpm
were unavailable; frontend results below were reviewed from pinned GitHub CI.

Tested Python file Git blob hashes (`git hash-object`, not commit IDs):

| File under `backend/tests/` | Blob |
|---|---|
| `bdd/features/steps/acceptance_steps.py` | `58505b6e364192235410a8ebd79dc9cbf76d5322` |
| `bdd/features/steps/requisition_steps.py` | `02250d84baf875b05b82a58355446d60134b22b4` |
| `requirements/test_uc02_applications.py` | `c110de1df31741a0b0a2a52d244e080c38ee014a` |
| `requirements/test_uc06_application_filters.py` | `5550dcf5b2363b590dede482ebf3620624fdee0f` |

## Executed checks

Commands were run from `HireTrack-105/backend/`, using the interpreter above in
place of `python`. PowerShell requires quoting the `@automated` argument; an
initial unquoted invocation produced a CLI argument error, not a product failure.
The quoted expression below matches the actual CI selection.

| Command | Baseline result | Result with #105 changes | Exit |
|---|---|---|---|
| `python -m pytest -q` | 519 passed, 5 skipped | Not repeated with this exact option set | 0 |
| `python -m pytest -q -rs` | Not executed before changes | 520 passed, 5 skipped | 0 |
| `python -m behave tests/bdd/features --tags "@automated" --format progress --no-snippets --logging-level ERROR` | 21 scenarios passed, 26 skipped | 43 passed, 4 skipped; 154 steps passed, 15 skipped | 0 |
| `python -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | 21 scenarios passed, 26 error; 80 undefined steps | 43 passed, 2 failed, 2 error; 160 steps passed, 2 failed, 7 undefined, 0 skipped | 1 |
| `python -m behave tests/bdd/features --tags "@automated and @uc07" --format progress --no-snippets --logging-level ERROR` | Not separately executed | All 5 UC07 scenarios passed, 42 other scenarios skipped; 19 steps passed | 0 |
| `python -m ruff check --select E9,F63,F7,F82 app tests` | Not separately executed | PASS | 0 |
| `git diff --check` from worktree root | PASS | PASS | 0 |

The five pytest skips are one opt-in browser test, three real-MongoDB tests in
`test_local_mongodb_integration.py`, and one real-MongoDB resume test in
`test_local_resume_mongodb_integration.py`. Required isolated local MongoDB/browser
configuration was absent. No new skip, xfail or weakened assertion was introduced.
One existing Starlette/httpx deprecation warning remains.

Reviewed CI: [run 43447827924](https://github.com/bufubro-1/HireTrack/actions/runs/43447827924)
at the exact baseline above: backend job SUCCESS; frontend `pnpm test` SUCCESS
(10 files, 77 tests), `pnpm lint` SUCCESS, `pnpm build` SUCCESS. These are remote
baseline results, not fresh local frontend results or CI for the uncommitted changes.

## UC and functional requirement mapping

Paths in the evidence column are under `backend/tests/`. PASS refers to the
executed local tests only; it is not acceptance of every requirement clause.

| UC / requirements | Executable evidence | Actual coverage and accountable remaining gap |
|---|---|---|
| UC01; FR-01, FR-02, FR-16, FR-18 | `requirements/test_uc01_requisitions.py`, `test_recruitment_read.py`; `bdd/features/requisitions.feature` | 6 BDD scenarios PASS, including real-login creation/publication audit assertions. Create/edit/publish/close, validation, role denials and requisition pagination covered in pytest. Canonical audit remains #89, Efe. |
| UC02; FR-03, FR-04, FR-05, FR-16, FR-18 | `requirements/test_uc02_applications.py`, `requirements/test_nfr06_processing_resilience.py`, `test_resume_storage.py`; `bdd/features/applications.feature` | 7 BDD scenarios PASS, including candidate access/replay. Verified bytes, version binding, rejected/expired/superseded grants, restart, concurrency, storage/DB failure and candidate access covered locally. Real S3/provider/TLS acceptance remains Efe/Emirhan under #69/#75/#106. |
| UC03; FR-06, FR-07, FR-08, FR-10, FR-18 | `requirements/test_uc03_assessments.py`, `test_application_workflow.py`, `ai/`; `bdd/features/assessments.feature` | 5 BDD scenarios PASS: profile/gaps/advisory/uncertainty, pending, failed anomaly, service transition denial and secret exclusion. Schema/evidence validation, scoring, failures and minimized persistence covered in pytest. Live provider/worker integration remains Kaan/Efe, #70. |
| UC04; FR-09, FR-10, FR-15, FR-16, FR-18 | `requirements/test_uc04_pipeline.py`, `test_application_workflow.py`; `bdd/features/pipeline.feature` | 5 BDD scenarios PASS. Pytest covers all 25 transition pairs, non-decision roles, manager job responsibility, optimistic revision conflicts, replay/concurrent writes, one notification and atomic DB failure. Real-MongoDB concurrency remains skipped; Efe/Emirhan/Umut, #71/#106. |
| UC05; FR-12, FR-13, FR-14, FR-16, FR-18 | `requirements/test_uc05_scorecards.py`, `test_application_workflow.py`; `bdd/features/scorecards.feature` | 5 BDD scenarios PASS. Pytest covers current assignment/role checks, revocation, strict ratings, incomplete drafts, immutable submitted versions, reopen/history and concurrency. Human frontend/browser acceptance remains Efe/Barkin/Umut, #71/#74/#106. |
| UC06; FR-11, FR-16; NFR-02, NFR-04 | `requirements/test_uc06_application_filters.py`, list/scope/limit cases in `requirements/test_uc02_applications.py`; `bdd/features/application_filters.feature` | Authentication and invalid-filter BDD scenarios PASS. Positive job/state filters FAIL (expected 200, actual 422). Limited-recruiter scope scenario has 3 undefined steps. Application cursor pagination/combined filters remain OPEN under #86, Efe; recruiter read-scope decision is queued below. |
| UC07; FR-16, FR-17, FR-18 | `requirements/test_uc07_administration.py`, `test_recruitment_read.py`; `bdd/features/role_management.feature` | All 5 role BDD scenarios PASS under actual `@automated` selection after #64; role updates are checked in DB with actor/time audit. Canonical audit/live administrative acceptance remains #89/#106, Efe/Emirhan/Umut. |
| UC08; FR-15, FR-18; NFR-04–06 | `requirements/test_uc08_notifications.py`, `test_application_workflow.py`; `bdd/features/notifications.feature` | 4 BDD scenarios PASS: safe pending event, privacy allowlist, no unauthorized event, decision/application/time traceability. Delivery retry scenario has 4 undefined steps. Canonical outbox, SES dispatch, ambiguity/reconciliation and retry exhaustion remain #89/#90, Efe with Emirhan/Umut. No delivery claim is made. |

The existing supplementary `application_workflow.feature` (3 scenarios) and health
feature (1 scenario) also pass. Totals include those four scenarios.

## NFR mapping

| Requirement | Evidence and status | Responsible unresolved work |
|---|---|---|
| NFR-01 | FastAPI HTTP suite and React/TypeScript/Vite baseline CI: static/runtime stack evidence available | Independent architecture review, Efe; no acceptance inferred |
| NFR-02 | Input validation suites and BDD denials PASS; positive application filtering remains FAIL | #86, Efe |
| NFR-03 | `requirements/test_nfr03_authentication.py`, `test_recruitment_read.py`, UC07 and candidate-access expiry/replay tests PASS | Live authentication/configuration acceptance, Efe/Emirhan/Umut |
| NFR-04 | Role/resource denial and candidate-safe projection tests PASS locally | TLS, real database/provider access and complete UC06 filters remain PARTIAL/UNVERIFIED; #75/#86/#106 |
| NFR-05 | New fixtures are synthetic; changed files reviewed for secrets; candidate metadata/log credential checks PASS | Whole-repository secret history/scanner enforcement not established by this diff; Emirhan/Efe |
| NFR-06 | `requirements/test_nfr06_processing_resilience.py`, `requirements/test_del0302_lease_renewal.py`, resume-storage/upload and AI retry/failure suites PASS locally | Real storage, MongoDB and SES interruption/dispatch acceptance pending; #69/#70/#90/#106 |
| NFR-07 | 520 pytest tests and 43 BDD scenarios PASS; four BDD acceptance gaps remain visible | #105 remains PARTIAL; Umut coordinates #86/#89/#90 and live evidence #106 |
| NFR-08 | Not executed by this task; no fresh k6/SonarCloud result claimed | Emirhan/Umut, #106; UNVERIFIED here |
| NFR-09 | GitHub CI observed; deployment itself not exercised | Efe/Emirhan, #75; UNVERIFIED here |

## Candidate-access independent handoff

Fresh full pytest includes all DEL-05 cases in `test_uc02_applications.py`:
uniform matching/mismatching/unknown 202 responses; malformed input redaction;
cooldown, email/application/source limits across instances and restarts; 599/600
second code boundary; five failures; code supersession; simultaneous single-use
exchange; fixed 900-second sessions; prior-session preservation; staff/upload grant
separation; exact candidate-safe fields; sender known/unknown/interrupted outcomes;
DB errors and no automatic application transition. These are local synthetic tests.

The additional #105 probe denies a valid token access to a different **existing**
application, verifies reading at second 899 does not extend expiry at second 900,
checks replay rejection, checks both documents are unchanged, and checks all fixture
collections and captured logs for the ephemeral code and session token. It resides
in the already CI-selected UC02 test file; no CI change is required.

The real-MongoDB candidate exchange/restart test is SKIPPED. Real SES delivery,
multi-process MongoDB rate limits, live logs and independent human acceptance
remain UNVERIFIED under #106/#90; developer tests and mocks do not close those gates.

## Open failures, decisions and next actions

| Gap | Evidence | Owner / next action |
|---|---|---|
| Job/state filtering and reachable application pages | Two original positive BDD assertions require 200; API rejects query parameters with 422. Existing limit-only tests do not prove pagination. | Efe, #86: implement reviewed request/response and add combined-filter/page-boundary tests; Umut retests. |
| Recruiter job-limited read scope | `application_filters.feature` requires a limited recruiter, while `applications.staff_scope` returns organization-wide staff reads and current role baseline does not define a recruiter job allowlist. Three steps remain undefined; no interviewer substitution or empty-fixture workaround was made. | Efe product/API + Umut QA: decide contract and fixtures before automating. See [decision queue](../../decisions.md#del-09-02--uc06-recruiter-read-scope-13-november-2026). |
| Failed-notification retry | Four original steps remain undefined; current implementation produces pending event metadata but no dispatcher/failure adapter. | Efe #90, Emirhan SES/runtime, Umut failure acceptance: deliver dispatcher/reconciliation interface; implement retry/ambiguity tests without inventing endpoints. |
| Canonical immutable audit | Embedded audit verified; append-only canonical audit is not established by these tests. | Efe #89; Umut verifies replay/materialization after implementation. |
| Five environment skips and live acceptance | Full pytest skip reasons above; local frontend dependencies absent; baseline frontend CI reviewed instead | #106 with Emirhan/Efe/Umut: authorized isolated MongoDB/browser and SES/S3 environment; preserve live-data boundaries. |

No issue checkbox or Project state was changed. Commit/push/PR operations and any
external evidence updates require task-specific authorization. A non-PM PR must
request `@bufubro-1`; independent human review and explicit merge authorization
remain required. The full Behave failure must be disclosed in the PR.

Suggested PR title: `test(qa): expand executable acceptance coverage and expose DEL-09-02 gaps`.
Describe the increase from 21 to 43 selected passing BDD scenarios, candidate privacy
probe, full pytest results, four remaining BDD gaps and skipped live integrations.
AI assistance: Codex implemented tests and reviewed evidence; human acceptance pending.

## Dated correction — 15 November 2026: PR #123 review follow-up

This addendum supersedes the earlier UC05/UC08 coverage claims and execution
counts above; the earlier dated evidence is retained as history. Status remains
**PARTIAL** for #105, UC01–UC08 / FR-01–18 / NFR-02–07.

With explicit user authorization, verified `origin/main`
`c5cb9eab9b1913a0b244bf1c327fbe005d08d831` was merged locally into the existing
task branch, producing `a5e56ab70798c5ffc3fd7727c0b95c5f0ddec0a2`.
The corrections below are uncommitted working-tree changes on that merge.
The main checkout's unrelated #107 work and both checkouts' PR-template edits
were preserved. No remote repository state was changed.

### Corrected executable evidence

- UC05 / FR-12, FR-13, FR-16, FR-18: create a valid owned draft through HTTP,
  revoke its interview assignment through HTTP, then POST that exact draft's
  `/submit` route. Assert 403, the actual request method/path, and equality of
  the complete persisted application before/after denial, including cards,
  audit, workflow revision and state. Keep unassigned draft-creation denial as
  a separate scenario with the same unchanged-document check.
- Test-first reproduction: adding the submit-route assertion to the old helper
  made the previously passing denial scenario fail. The corrected scenario
  passes without altering production authorization behavior.
- UC08 / FR-15, FR-18 / NFR-04: retain the original content-generation privacy
  scenario and its assertions as pending implementation under #90. Remove the
  metadata-only aliases that falsely implemented those steps. A separately
  named automated scenario verifies the event projection's exact field
  allowlist and excludes injected synthetic prompt/rationale metadata.
- UC03 / FR-08: link the synthetic completed assessment to
  `resume.assessment_id`, matching current main's assessment read contract.
  A compatibility run first reproduced a missing-profile failure with the old
  unlinked fixture; the fixed fixture preserves the profile assertions.

Tested Git blob hashes (not commits): `acceptance_steps.py`
`51658375fce775ccedf0e7ab55feb02f8a2b3002`, `scorecards.feature`
`172d38f8d958b67d58836d3bb365285629272564`, `notifications.feature`
`ae42e50a50313fd6ae63db275eae153d14be67b3`.

### Fresh verification

Behave and Ruff used the existing Windows Python 3.14 interpreter documented
above, from `HireTrack-105/backend`. No packages were installed.

| Command | Actual result |
|---|---|
| `python -m behave tests/bdd/features --tags "@automated" --format progress --no-snippets` (actual CI expression/options) | PASS: 44 scenarios; 5 skipped; 159 steps passed, 19 skipped |
| `python -m behave tests/bdd/features --tags "@automated and @uc07" --format progress --no-snippets` | PASS: all 5 UC07 scenarios selected and passed |
| `python -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | FAIL: 44 scenarios passed, 2 failed, 3 error; 11 undefined steps; no scenarios or steps skipped |
| `python -m ruff check --select E9,F63,F7,F82 app tests` | PASS |

Full pytest on the merged working tree used the existing runner image with
read-only backend/API mounts and disabled networking (no service credentials):

```powershell
docker run --rm --network none --entrypoint python -v C:/Users/Msi/Desktop/HireTrack-105/backend:/workspace/backend:ro -v C:/Users/Msi/Desktop/HireTrack-105/api:/workspace/api:ro hiretrack-int-runner:local -m pytest -q -rs -p no:cacheprovider
```

Result: **818 passed, 12 skipped**, exit 0, one existing Starlette deprecation
warning. Skips: one browser, seven isolated-MongoDB cases, and four boto3 SDK
cases (boto3 is absent from the existing image). These are retained UNVERIFIED
boundaries, not passing SDK/live-service evidence. An earlier container attempt
omitted the API mount and stopped at collection with nine missing-OpenAPI errors;
correcting the mount produced the result above, without changing test assertions.
Pre-merge task-branch full pytest was separately 520 passed / 5 skipped; it is
historical baseline evidence, not the merged-suite result.

The unchanged frontend was checked using existing image `hiretrack-int-runner:local`
(`sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`),
with network disabled and working directory `/workspace/frontend`.
A byte comparison covered 45 local frontend files: all matched the image except
`.env.example` (an example file, not a build/test input). No dependency was installed.
Commands were `docker run --rm --network none --entrypoint sh -w /workspace/frontend
hiretrack-int-runner:local -c 'pnpm test && pnpm lint && pnpm build'` and, after
the test failure stopped that chain, a separate container executing `pnpm lint`
and `pnpm build` and checking both exit codes. `pnpm test`: **75 passed, 2 failed**
in `JobManagement.test.tsx` (create/publish/close exceeded 5000ms; edit could not
find the save button). Both lint and build passed. Frontend remains RED; no root
cause or fix is claimed. Barkın owns frontend investigation; Umut retests (#106).

### Remaining acceptance gates and handoff

The UC/FR/NFR mapping above remains applicable with these corrections: UC05 now
has six passing BDD scenarios, while UC08 has four passing metadata/authorization/
traceability scenarios and two pending content/retry scenarios. Eleven undefined
steps comprise recruiter scope (3), actual message content privacy (4), and
notification retry (4). Positive job/state filtering still fails with 422 instead
of 200 (#86, Efe); recruiter read scope requires Efe's recorded product/API
decision; content generation/dispatch/retry remains #90 (Efe, Emirhan, Umut).
Canonical audit (#89) and live-service acceptance (#106) remain separate gates.
Do not weaken these assertions or close #105 based on selected green scenarios.

New changes affect tests/evidence only. No API, persistence, RBAC, AI decision
boundary, dependency, CI policy or deployment behavior was changed by this fix.
Fixtures are synthetic. Independent human review remains pending; the authorized
future PR update must retain the PM reviewer and disclose full Behave/frontend
failures and environment skips. Record acceptance evidence in #105, PR #123 and
the owner's weekly report only when external updates are authorized.

Suggested PR follow-up: `test(qa): exercise revoked scorecard submission and separate notification privacy coverage`.

Publication authorization: after the checks above, the user authorized sending
the corrections and report to GitHub. The final published revision and CI state
belong in PR #123. This authorization does not close #105, resolve review threads,
establish human acceptance, or authorize a merge into main.

## Dated follow-up — 15 November 2026: independent pagination acceptance

Status remains **PARTIAL** for #105. The earlier two PR #123 review corrections
are already published in `03f681d84d8afc39146ac64640dfb60550edae4e`; this follow-up
does not repeat them or claim that a new reviewer accepted them.

### Scope and source identities

The existing `feature/105-acceptance-coverage` worktree was reused at `03f681d`.
Its product baseline is `c5cb9eab9b1913a0b244bf1c327fbe005d08d831`. Verified
GitHub main is now `ebbe6959a5c1a1ba7148e99b42ae4645353346a0`; it is not present
locally and was not fetched/merged. These results describe the pinned task
source, not a fresh execution of moving main. No application/API, dependency,
CI/security setting or existing PR-template edit was changed.

Added three executable BDD scenarios for the frontend-confirmed #86/#138
`job_id`/`state`/`cursor` contract (UC-06; FR-11/16/18; NFR-02/04/07):

1. Follow a 27-record combined-filter result through default 20/7 pages among
   81 out-of-order records. Require no missing/duplicate records, stable order,
   active filters on every page, final null cursor and a fresh unfiltered first
   page when clearing filters. Wrong-job and wrong-state distractors are separate.
2. Follow nine interviewer assignments through 2/2/2/2/1 pages, with 25 earlier
   unassigned records. Require exactly the assigned records, demonstrating that
   authorization applies before pagination, rather than truncating the global list.
3. Read two seven-record pages as administrator out of 23 applications. Require
   exactly one actor/time/action audit record on the 14 returned records and no
   audit entries on the other nine.

The new scenarios are tagged `@pagination_contract @pending_implementation`.
They execute real HTTP assertions in full Behave and fail on the task's old
limit-only endpoint; `pending_implementation` does not skip them in the full run.
They are not labeled `@automated` or accepted until the backend integration gate
is satisfied. Existing scenarios/assertions and undefined steps were retained.
Fixtures are synthetic; FastAPI routing/authentication use mongomock and the
existing isolated application fixture. No cloud/real-MongoDB proof is claimed.

Tested Git blobs (working-tree contents, not commits):

| File | Blob |
|---|---|
| `backend/tests/bdd/features/application_filters.feature` | `ea3ced5903ee54faad59e74d48f6fb16baf73725` |
| `backend/tests/bdd/features/steps/application_pagination_steps.py` | `f0e6bb09d19e698c15355d06f0c26051b5411e43` |

### Separate unmerged implementation candidate

PR #138's description still says contract-only, but its file diff and Efe's
[#86 handoff](https://github.com/bufubro-1/HireTrack/issues/86#issuecomment-6893934877)
identify implemented code at `5493a5fc29adc42887a589a23554d9cf9051c2e0`.
That code was not copied into this task branch or merged into main.

An allowlisted temporary directory was populated with this task's backend
app/tests plus `api/openapi.yaml` (98 files, including the new step module),
excluding Git history, `.env`, virtualenvs, candidate data and personal reports.
Only these two files were overlaid from PR #138's exact SHA through read-only
GitHub content retrieval:

| Overlay | Git blob |
|---|---|
| `backend/app/applications.py` | `e76bd8984b5823e780f93ef5272315084dab862a` |
| `api/openapi.yaml` | `a288f9d0debadd83fd5659e002bb2775f0dfa137` |

Candidate backend directory:
`C:/Users/Msi/AppData/Local/Temp/hiretrack-105-pagination-7674436169/backend`.
This is a composed local contract/implementation probe, not the complete PR #138
checkout, not a merged release and not approval of PR #138. Its full pytest suite
was not executed; the full-pytest result below belongs to the unchanged task
product source plus the new BDD tests.

### Fresh commands and actual outcomes

Host commands use the existing
`C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe` in place of
`python`: Windows Python 3.14.0 / Behave 1.3.3. Working directory is
`HireTrack-105/backend` unless marked candidate. No dependencies were installed.

| Source / command | Actual result |
|---|---|
| Task before new scenarios: `python -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | Exit 1; 44 passed / 2 failed / 3 error; 11 undefined steps; no scenarios skipped; 4.362s |
| Task with new scenarios: `python -m behave tests/bdd/features/application_filters.feature --tags '@pagination_contract' --format pretty --no-snippets --logging-level ERROR` | RED, exit 1; 3 failed / 5 skipped. Combined filters return 422; other cases lack `next_cursor` |
| Candidate: `python -m behave tests/bdd/features/application_filters.feature --tags '@pagination_contract' --format progress --no-snippets --logging-level ERROR` | GREEN; all 3 new scenarios passed; other scenarios excluded by the diagnostic tag |
| Candidate: `python -m behave tests/bdd/features/application_filters.feature --tags 'not @pagination_contract' --format progress --no-snippets --logging-level ERROR` | Exit 1; 4 passed / 1 error / 3 skipped; both original positive-filter scenarios passed; recruiter-scope decision still has 3 undefined steps |
| Task with new scenarios: `python -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | Exit 1; **44 passed / 5 failed / 3 error**, 0 scenarios skipped; 168 steps passed / 5 failed / 4 skipped / 11 undefined; 9.366s |
| Task with new scenarios: `python -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets` | Exit 0; **44 passed / 8 skipped**; 159 steps passed / 29 skipped; 5.015s. This is the actual CI expression/options, not full acceptance |
| Task: `python -m behave tests/bdd/features --tags '@automated and @uc07' --format progress --no-snippets --logging-level ERROR` | Exit 0; all **5 UC07** scenarios passed; 47 other scenarios skipped |
| Candidate: `python -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | Exit 1; **49 passed / 0 failed / 3 error**, 0 scenarios skipped; 177 steps passed / 11 undefined; 9.911s |
| Task: `python -m ruff check --select E9,F63,F7,F82 app tests` | Exit 0 |

Final `git diff --check` passed. A stdlib-only document check verified both
appended report prefixes against HEAD, all five local file links, whitespace
and balanced fenced blocks; the new step module's whitespace also passed.
The preserved PR-template blob remains `393201429f31a60ee3b8d86ad5cabe0e77020799`;
product/API/frontend/CI paths have no working-tree diff. Git's existing LF/CRLF
normalization notice was retained and is not a test failure.

Full pytest used the existing Linux QA image, Python 3.12.16 / pytest 9.2.0,
with network disabled and only app/tests/API mounted read-only. From the task root:

```powershell
docker run --rm --network none --volume 'C:/Users/Msi/Desktop/HireTrack-105/backend/app:/workspace/backend/app:ro' --volume 'C:/Users/Msi/Desktop/HireTrack-105/backend/tests:/workspace/backend/tests:ro' --volume 'C:/Users/Msi/Desktop/HireTrack-105/api:/workspace/api:ro' sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779 python -m pytest tests -q -rs --tb=short -p no:cacheprovider
```

Result: exit 0, **818 passed / 12 skipped**, one retained Starlette/httpx warning,
50.73s. Skips remain one browser, seven opt-in real-MongoDB and four missing-boto3
SDK cases. No image build/pull or install was performed; the reused image is not a
fresh reproduction of the current backend dependency lockfile.

Frontend code was unchanged, so no new frontend runtime pass is claimed. Reviewed
[CI run 43712395437](https://github.com/bufubro-1/HireTrack/actions/runs/43712395437)
on published PR #123 head `03f681d`: backend and frontend jobs SUCCESS. Its frontend
job runs `pnpm test`, `pnpm lint`, `pnpm build`; it predates these uncommitted BDD
changes. The earlier recorded local default frontend failures remain disclosed;
this task did not fix them or use green CI as full-product acceptance.

### Mutation sensitivity and residual gates

In the temporary candidate only, three deliberate changes were applied separately:
force `next_cursor` to null; omit interviewer scope from the query; audit all
documents instead of the returned page. The corresponding scenario at
`application_filters.feature:40`, `:47`, or `:53` was executed with:

```powershell
python -m behave tests/bdd/features/application_filters.feature:40 --format progress --no-snippets --logging-level ERROR
python -m behave tests/bdd/features/application_filters.feature:47 --format progress --no-snippets --logging-level ERROR
python -m behave tests/bdd/features/application_filters.feature:53 --format progress --no-snippets --logging-level ERROR
```

Each mutation caused its scenario to FAIL, exit 1, without an undefined-step
error. The implementation was restored after each probe; original bytes were
restored and the `applications.py` Git blob reverified before the final candidate
full-Behave run. Initial harness setup/summary-matching mistakes were corrected;
they were not product failures or included in the test counts above.

The five task-branch assertion failures are the two original filters plus three
new pagination-contract checks. They all pass in the unmerged implementation
candidate. This narrows the next integration check; it does not establish that
the task branch/main now implements pagination or that PR #138 may be merged.

The remaining 11 undefined steps still belong to recruiter job-limited scope (3),
actual notification content privacy (4), and failed-notification retry (4).
Recruiter scope needs Efe's recorded product/API decision; interviewer scope was
tested separately and was not substituted for that unresolved requirement.
Content/dispatch/reconciliation interfaces remain #90, Efe with Emirhan/Umut.
Full live acceptance remains #106; canonical audit remains #89.

Changes are test/evidence only and remain local until separately authorized
commit/push/PR updates. Keep #105 open and record these actual failures, candidate
limits and unresolved owners in any handoff. A future authorized PR #123 update
must preserve the PM reviewer and must not auto-resolve review threads, claim
full acceptance or close #105. Suggested follow-up summary: add independent
page-completeness/scope/audit BDD checks, document RED task source versus GREEN
unmerged implementation, and retain the outstanding product decisions/interfaces.

## Dated follow-up - 15 November 2026: integrated QA checkpoint

The user authorized fetching current main and integrating it into the existing
#123 task branch, without committing/pushing. `git fetch origin main` verified
`0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`; the subsequent
`git merge --no-commit --no-ff origin/main` is locally resolved but uncommitted.
Both independent weekly-report appendices were preserved during the sole conflict.
The unrelated PR-template edit is unchanged. No new branch or worktree was created.

Added `backend/tests/test_del0902_candidate_mongodb.py` (blob
`8b0fc68922feebd3b87fe517d91d64de42fe0d05`): two opt-in, localhost-only real-MongoDB
tests independently verify shared code-request/attempt budgets, supersession,
privacy/scope, no application mutation, API restarts and fixed session expiries.
Both passed; deliberately extended lifetime and loosened attempt-limit mutations
failed their intended assertions in disposable copies. No production code was
mutated. The unmodified tests subsequently passed with the remaining local
service checks.

Fresh test inputs were current main plus this PR's test delta and the new cases.
A normalized-byte comparison after the authorized merge found zero mismatches
across all 152 candidate backend app/test, API and frontend files. See the
[testing-report draft](DEL09_TESTING_REPORT.md) for exact commands, source identities,
all retained skips, setup mistakes and environment limits.

- Offline full pytest: 818 passed / 14 skipped; separate opt-in local MongoDB and
  Chromium/API run: all 10 previously environment-gated cases passed. Four SDK
  cases remain unverified because boto3 is absent from the existing runner.
- Full Behave: 44 passed / 5 failed / 3 error, 11 undefined steps; actual CI
  selection: 44 passed / 8 skipped; all five UC07 cases also passed separately.
- Main frontend default `pnpm test`: 90 passed / 5 failed. Serial diagnostic:
  95 passed. Lint/build passed. No configuration, timeout or assertion was weakened.
- [PR #111 review](PR111_INDEPENDENT_REVIEW.md): 114 committed frontend tests pass
  serially; the separate uncertain-scorecard-operation probe fails at the intended
  assertion. The shared unmerged pagination dependency is independently reproduced.
- [Cloud checkpoint](DEL0903_CLOUD_ACCEPTANCE.md): BLOCKED before navigation;
  no verified same-release origin is available in inspected sources. Zero cloud
  cases executed. Local results do not close #106.

#105 remains PARTIAL. Existing #86/#138, recruiter-scope, #89/#90 and #106 gates
are unchanged; #76 also needs reviewed security/performance/Sonar and quantitative
coverage evidence. The two earlier PR #123 corrections are already addressed at
code/test level; the human reviewer still controls the current review decision.
No commit, push, review/Issue/PR change, acceptance checkbox, main merge, deployment
or external submission was performed in this follow-up. New QA changes are tests
and evidence only; upstream main changes are imported work, not QA implementation.

## Later 16 November local integration checkpoint

[The exact-source integration and frontend stability record](DEL09_INTEGRATION_CHECKPOINT_2026-11-16.md)
adds fresh evidence without replacing the historical results above. Main `4cba255`
plus #138 `5956072` and #123 `601eb9a` passed 948 pytest cases with six explicit
skips. Full BDD passed 52 scenarios with two notification errors/eight undefined
steps; selected BDD passed 47 with seven skips. One real local Chromium/API/MongoDB
journey passed separately. These are uncommitted candidate results, not merged
implementation, live cloud or course acceptance.

The default frontend timeout was reproduced, a two-worker test-runner mitigation
was prepared, and four updated default executions passed all 95 tests, including
one simultaneous with full backend pytest. Line/branch coverage is still not
measured; #89/#90/#103/#106 and independent human review remain open.

**Separate publication-source verification:** After authorized preservation of
remote #123 and main histories, source `6e06962` passed **894 pytest cases / six
skips**, **47 automated BDD / seven skips**, one real local browser journey,
default frontend **95/95**, lint/build and Ruff. Full Behave retains **47 passed /
five failed / two error, eight undefined** because #138 and #90 remain separate
dependencies. See the final section of the checkpoint; the earlier 948 result
belongs only to the trial candidate containing #138. No acceptance is inferred.
