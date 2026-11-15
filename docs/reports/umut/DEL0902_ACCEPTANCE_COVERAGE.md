# DEL-09-02 — Acceptance coverage and unresolved gaps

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
