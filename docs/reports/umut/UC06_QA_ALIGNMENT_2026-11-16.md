# UC-06 QA alignment and PR #150 review - 16 November 2026

**Final published-source verification:** On `03db9f0c841562a2b1b61ae1fc1e471f25ad8eb0`,
`python -B -m pytest tests -q -rs -p no:cacheprovider --tb=short` passed
**848 / 14 skipped**, exit 0 (32.49s), including the concurrent 18-case module.
Its targeted run also passed all 18 cases. [GitHub CI run 43879139492](https://github.com/bufubro-1/HireTrack/actions/runs/43879139492)
completed SUCCESS for both backend and frontend at that exact head. This
supersedes the earlier exclusion assumption; the earlier failure is retained
below. Full BDD's five failures and eight notification undefined steps remain.


**Publication checkpoint - 16 November 2026:** Test correction committed as
`e40875bd6e7907d303156c296255f5a255868fea`. Fresh corrected-commit pytest: **830 passed / 14 skipped**, exit 0;
full Behave: **47 passed / 5 failed / 2 error**, eight undefined steps, exit 1;
automated Behave: **47 passed / 7 skipped**, exit 0; Ruff: PASS.
The earlier failed full-suite run below remains historical evidence. No root
cause or fix is claimed for its transient concurrent-scorecard failure.
A concurrent commit, `c068a2041f485cfa957e012db2cf2cb70f36898e`, added the
other isolation test and report before documentation was committed; both are
therefore included in published head `03db9f0`. Earlier exclusion statements
were incorrect and are corrected here without rewriting shared history. Human review and real-MongoDB acceptance remain pending.


Owner: Umut Ergin Kaya (`@umuterginkaya`). Tracking: #150 / #105 / PR #123;
UC-06, FR-11/16, NFR-04. **PARTIAL - independent review and acceptance pending.**

## PR #150 review

Reviewed documentation head `9c3bf3341d3d0af39814ab7b786aa3af32029c07`:
its three-file diff, SDD-D01 role decision, OpenAPI application reads,
`applications.staff_scope`, design role table and the original BDD scenario.
The five repository source-link targets exist in that head's tree.
No actionable defect was identified in the reviewed scope clarification.
Organization-wide recruiter reads agree with the existing single-organization
policy. Hiring-manager transitions remain assigned-job operations; interviewer
reads remain assignment-scoped. This is a static review, not runtime evidence
for #150, independent human approval, a posted GitHub review or merge authority.
The requested QA corrections below apply that direction explicitly.

## Implementation and traceability

The obsolete "Recruiter cannot access applications outside authorized scope"
scenario required an unsupported recruiter job allowlist. It is deliberately
replaced by a named organization-wide recruiter scenario, not silently converted
to an interviewer. Two applications belong to two actual, distinct published
synthetic jobs. Exact list IDs and both detail IDs/job IDs are asserted.
A separately named interviewer scenario verifies a real assigned record and
list exclusion plus 404 for an existing unassigned record. Anonymous and
unsupported-role list/detail requests independently assert 401 and 403.

These three `@read_scope` cases are `@automated`. Existing positive filters and
three pagination/scope/admin-audit cases retain their assertions and pending
labels; they still execute and fail in full Behave. Candidate own-resource
privacy, assigned-manager transition, human-only recruitment, revoked-scorecard
submission and notification projection tests are unchanged. No production
RBAC, endpoint, API schema, dependency, CI selection or provider behavior changed.

The candidate MongoDB helper now rejects every comma-containing authority before
constructing MongoClient or passing settings to API creation. Single loopback
hosts retain the existing policy. Twelve connection-free regression cases cover
mixed/remote seeds, multiple local seeds, credentials, database paths, query,
fragment, SRV scheme, valid IPv4/IPv6/localhost and absent opt-in.
Before the fix: 1 failed / 11 passed; the mixed-seed case reached the sentinel
client. After the fix: 12 passed. No DNS or database connection was made by these
regressions. Before step implementation, new BDD scenarios reported 9 undefined
steps; after implementation all three execute and pass.

## Source and fresh checks

Base HEAD: `a047e768cf2d1bc6742d25c8012c46af30de3798` in the existing
`HireTrack-105` worktree. GitHub #123 head matched this SHA. Live main ref was
`0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`, verified as an ancestor of HEAD.
Changes are **uncommitted**: no corrected commit SHA exists yet. The following
SHA-256 manifest identifies the exact changed test inputs used for these runs.

| Test input | SHA-256 |
|---|---|
| `backend/tests/test_del0902_candidate_mongodb.py` | `8f5a33e09aecf0c44081e77dc0ae4f74d13fb5dc82641dfaa63208dc71b6b78a` |
| `backend/tests/test_candidate_mongodb_guard.py` | `7c79f9e3d729530c3c2e7c3c1915996f08420e0ac46df07808ad9f2bf2953689` |
| `backend/tests/bdd/features/application_filters.feature` | `a61a457edb80d848d2a3a48227e7504dae066c74a67eb7d3d14ca48b2a9598fe` |
| `backend/tests/bdd/features/steps/application_scope_steps.py` | `93f0b231877886aa02495b992a3c095dc7e0127cbe8ae344c1bdca53c6f70879` |

A concurrently present untracked test module, `backend/tests/test_del0902_candidate_mongodb_isolation.py`, was not authored by this task and is preserved. Its 18 cases were included in full pytest. SHA-256: `f3cf245bb615acf0f2eedc1471db8b24ca8ee0b7d4dd7a7a5c4afa311924118d`. This is disclosed so the full-suite total is not attributed solely to the twelve new guard cases.

Environment: Windows, CPython 3.14.0; reused interpreter
`C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe`.
No dependencies installed. Commands below ran from `backend/`; all use `python -B`.

| Arguments after `python -B` | Fresh result |
|---|---|
| `-m pytest tests/test_candidate_mongodb_guard.py tests/test_del0902_candidate_mongodb.py -q -rs -p no:cacheprovider --tb=short` | 12 passed, 2 skipped; exit 0 |
| `-m behave tests/bdd/features/application_filters.feature --tags '@read_scope' --format progress --no-snippets` | 3 passed, 7 unselected scenarios skipped; 9 steps passed; exit 0 |
| `-m behave tests/bdd/features/application_filters.feature --format progress --no-snippets --logging-level ERROR` | 5 passed, 5 failed, 0 undefined; exit 1 |
| `-m pytest tests -q -rs -p no:cacheprovider --tb=short` | 847 passed, 1 failed, 14 skipped; exit 1 |
| `-m pytest tests/test_application_workflow.py::test_concurrent_submit_and_reopen_cannot_duplicate_versions -q -p no:cacheprovider --tb=short` | 1 passed; exit 0 |
| `-m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | 47 passed, 5 failed, 2 error; 8 undefined steps, no scenario skips; exit 1 |
| `-m behave tests/bdd/features --tags '@automated' --format progress --no-snippets --logging-level ERROR` | 47 passed, 7 skipped; 168 steps passed; exit 0 |
| `-m ruff check --select E9,F63,F7,F82 app tests` | PASS; exit 0 |

The full pytest failure was the unchanged concurrent submit/reopen test: all four
reopen attempts returned 409 instead of one 201. Its isolated rerun passed;
the workflow CI selection containing it also passed. Root cause is UNVERIFIED;
these passes do not erase the full-suite failure. A Starlette/httpx deprecation
warning remains. No assertion was weakened to hide this result.

Full BDD's five failures remain positive job/state filtering and the three
pagination/scope/admin-audit cases awaiting #86/#138 integration. Its two errors
and eight undefined steps are original message-content privacy and retry under
#90. The old recruiter scenario's three undefined steps have been replaced by
executed accepted-policy assertions; no full-product acceptance is claimed.

### Actual backend CI selections, run locally

The backend test/lint selections were read from `.github/workflows/ci.yml` and
executed separately with the reused interpreter. Exact pytest selections:

```sh
python -B -m pytest tests/test_health.py tests/test_schema_validation.py tests/test_fixtures.py tests/test_recruitment_read.py tests/test_ses_client.py -q
python -B -m pytest tests/requirements/test_uc01_requisitions.py tests/requirements/test_nfr02_input_validation.py tests/requirements/test_nfr03_authentication.py tests/requirements/test_uc07_administration.py -q
python -B -m pytest tests/ai -q
python -B -m pytest tests/requirements/test_uc02_applications.py tests/requirements/test_nfr06_processing_resilience.py tests/requirements/test_uc06_application_filters.py tests/test_resume_storage.py tests/test_s3_client.py tests/test_s3_runtime_wiring.py -q
python -B -m pytest tests/requirements/test_uc03_assessments.py tests/requirements/test_uc04_pipeline.py tests/requirements/test_uc05_scorecards.py tests/requirements/test_uc08_notifications.py tests/test_application_workflow.py -q
python -B -m behave tests/bdd/features --tags @automated --format progress --no-snippets
python -B -m ruff check --select E9,F63,F7,F82 app tests
```

Results in pytest order: 92 passed / 1 skipped; 49 passed; 390 passed;
132 passed / 4 skipped; 97 passed. All exit 0. The actual BDD selection also
passed 47 scenarios / 7 skipped; lint passed. This is local CI-selection evidence,
not a fresh GitHub Actions run or a Python 3.12 CI environment. Frontend checks
were not rerun for this backend-test/documentation delta; prior failures remain
historical and unresolved.

## Remaining gates and publication draft

The MongoDB opt-in variable was absent. Nine database-gated cases and one browser
case were skipped in full pytest; four SDK cases skipped because boto3 is absent.
No real MongoDB/browser/S3/SES/provider/TLS acceptance was performed. Corrected
commit-SHA local MongoDB evidence remains required after publication preparation.
#138 integration and its own isolation fix remain Emirhan's separate work;
#90 notification interfaces, #89 canonical audit and #106 same-release cloud
acceptance remain independent gates. #105 stays PARTIAL; no checklist closes.

Suggested PR #123 update (draft only):

> Align UC-06 with the existing single-organization recruiter read policy from
> SDD-D01 and PR #150. Replace the obsolete recruiter job-allowlist precondition
> explicitly; add separate real-resource interviewer and anonymous/wrong-role
> denials. Reject multi-seed MongoDB URIs before test clients are created, with
> twelve connection-free guard regressions. Preserve filter/pagination, candidate
> privacy and human decision boundaries. Fresh local checks and the full-suite
> failure are recorded in this report; no full-product acceptance is claimed.

Human independent review of #150 and the #123 correction remains required,
including PM reviewer `@bufubro-1` on #123. Review drafts and corrected-source
checks belong in #150/#123, #105 and the current weekly report when publication
is separately authorized. No commit, push, review submission, PR modification,
merge, deployment or Issue change was performed. Existing PR-template edits are
preserved and excluded. The historical PDF is unchanged and does not represent
this new verification snapshot.

Final static verification: `git diff --check` passed. Local links in the new evidence and weekly report resolve; test-input hashes were rechecked after verification. Existing PR-template edits are excluded from this task.

## Corrected-commit verification and authorized publication

At the user's explicit instruction, commit/push and publication of the review
comment and QA evidence are now authorized; merge is not part of this action.
The earlier draft/uncommitted statements describe the preceding phase.
On `e40875bd6e7907d303156c296255f5a255868fea`, fresh commands from `backend/`:

```sh
python -B -m pytest tests -q -rs -p no:cacheprovider --tb=short --ignore=tests/test_del0902_candidate_mongodb_isolation.py
python -B -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR
python -B -m behave tests/bdd/features --tags '@automated' --format progress --no-snippets --logging-level ERROR
python -B -m ruff check --select E9,F63,F7,F82 app tests
```

Results respectively: **830 passed / 14 skipped** (exit 0); **47 passed / 5 failed /
2 error, 8 undefined** (exit 1); **47 passed / 7 skipped** (exit 0); **PASS** (exit 0).
The pytest ignore excludes only the external untracked 18-case module, which was not in the targeted test commit `e40875b`. It was subsequently
committed by the concurrent work as `c068a20` and included in the published
branch; the 830-pass run verifies the earlier test commit subset, not the
complete published head.
The previous working-tree run included that module and had 847 passes and one
failure. Neither earlier failure nor later passing result is suppressed.
The test-helper correction is code-level evidence only; corrected-SHA real
MongoDB persistence still requires separately recorded local-service evidence.
Publication will request PM re-review rather than resolving existing threads or
changing the CHANGES_REQUESTED decision. No acceptance checkbox is changed.
