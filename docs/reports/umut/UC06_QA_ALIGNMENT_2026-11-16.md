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


## S3 isolation follow-up — 16 November 2026

**Tracking:** #123 / #105 / DEL-09-02, UMU-01/02; UC-02/06 and NFR-04.
**Disposition:** Local correction verified; uncommitted, unpublished, corrected-SHA
CI and independent human review pending. This is PM-authorized implementation
prepared with Codex assistance; Umut remains the task owner.

### Source and scope

PR base: `6652ea51d259cada86dc666da43cc0197d0f5302`.
Current main independently read through GitHub's ref API:
`c6446ab286621f869360a0d8ad5ae706a3b617b4`.
Implementation workspace: `/tmp/hiretrack-pr123-s3-fix`, branch
`fix/123-ambient-s3-isolation`. Efe explicitly authorized fetching the PR branch
and creating this separate worktree. No merge, commit, push, PR/Issue modification,
review submission, deployment or acceptance-checkbox change occurred.

`candidate_database()` now supplies `s3_region=None` and `s3_resume_bucket=None`
explicitly. Four regressions enter that helper and the real `create_app` lifespan
under absent, region-only, bucket-only and complete ambient S3 settings. Both
MongoDB construction boundaries are replaced with mongomock and the S3 factory
is replaced before startup. Its call count is asserted after startup because
production deliberately catches provider-construction errors. No external
MongoDB or AWS connection can occur in those four cases.

The CI change adds exactly one selection step to the existing backend job:
`python -m pytest tests/test_del0902_candidate_mongodb.py tests/test_del0902_candidate_mongodb_isolation.py -q -rs`.
A parsed YAML comparison confirms every previous step, job and permission remains
unchanged. This narrow change was selected by Efe; the broader #162 remains
separate. The two real-MongoDB cases skip without opt-in; the four new regressions
run without database, SDK, cloud credentials or network prerequisites.

### Fresh execution evidence

Environment: Linux; existing CPython 3.14.9, pytest 8.4.2, mongomock 4.3.0,
Behave 1.3.3 and Ruff 0.17.3. No dependencies or Docker images were installed or
pulled. This is a reused environment, not a claim that the Python 3.12 CI/locked
environment was reproduced. All Python commands ran from the worktree's
`backend/` directory using this exact offline prefix:

```sh
env -u HIRETRACK_TEST_MONGO_URI -u HIRETRACK_RUN_BROWSER_TEST -u S3_REGION -u S3_RESUME_BUCKET PYTHONDONTWRITEBYTECODE=1 /home/eeu/Masaüstü/HireTrack/backend/.venv/bin/python
```

| Arguments after the prefix | Actual result |
|---|---|
| `-m pytest tests/test_del0902_candidate_mongodb_isolation.py -q -rs -p no:cacheprovider --tb=short`, before editing | 18 passed; exit 0 |
| Same command, new regressions before fixture correction | 19 passed / 3 failed; exit 1: both partial settings fail startup, complete settings reach the blocked S3 factory |
| `-m pytest tests/test_del0902_candidate_mongodb.py tests/test_del0902_candidate_mongodb_isolation.py -q -rs -p no:cacheprovider --tb=short`, after correction | 22 passed / 2 opt-in MongoDB skips; exit 0 |
| `-m pytest tests -q -rs -p no:cacheprovider --tb=short` | 852 passed / 14 skipped; exit 0; 14.03 seconds |
| `-m behave tests/bdd/features --tags @automated --format progress --no-snippets --logging-level ERROR` | 47 scenarios passed / 7 skipped; 168 steps passed / 26 skipped; exit 0 |
| `-m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | 47 scenarios passed / 5 failed / 2 error; 177 steps passed / 5 failed / 4 skipped / 8 undefined; exit 1 |
| `-m ruff check --no-cache --select E9,F63,F7,F82 app tests` | All checks passed; exit 0 |

The initial regression prototype also asserted mongomock index readiness, which
is unrelated to S3 isolation and was false in the double. That assertion was
removed before the valid red/green run above; no production index logic changed.
One existing Starlette/httpx deprecation warning remains. The 14 full-pytest skips
are nine opt-in MongoDB cases, one opt-in browser case and four SDK cases because
boto3 is absent. Those SDK cases remain UNVERIFIED in this runner.

The separate real-MongoDB invocation was:

```sh
env -u HIRETRACK_RUN_BROWSER_TEST HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:32772 S3_REGION=eu-north-1 S3_RESUME_BUCKET=synthetic-unrelated-bucket PYTHONDONTWRITEBYTECODE=1 /home/eeu/Masaüstü/HireTrack/backend/.venv/bin/python -m pytest tests/test_del0902_candidate_mongodb.py tests/test_del0902_candidate_mongodb_isolation.py tests/test_candidate_mongodb_guard.py -q -rs -p no:cacheprovider --tb=short
```

**36 passed / 0 skipped**, exit 0. Both original real candidate persistence tests
ran with complete synthetic ambient S3 configuration and retained their actual
sender and restart/session/rate-limit/privacy assertions. MongoDB used the
already available pinned image
`sha256:8bb4442761a63a8dda452744082cdac9644b429807eb977b42324a63cef59ca4`,
a dedicated container bound only to `127.0.0.1`, with tmpfs database/config paths.
Only that container and its own volumes were removed afterward; no existing
MongoDB was accessed or cleaned. This is separate local integration evidence,
not a combined full-suite/live-cloud result.

The five full-Behave failures remain the two job/state filters and three complete
pagination/interviewer-scope/administrator-audit scenarios in
`application_filters.feature`. The two errored notification scenarios retain
eight undefined outbound-content/retry steps. These are the previously disclosed
#138/#90 gaps, not fixed or hidden by this correction. Frontend was unchanged and
not rerun locally; its historical failures remain preserved in the weekly report.

### Exact uncommitted input fingerprints

There is no corrected commit SHA yet. These SHA-256 hashes identify the tested
fixture, new regressions and workflow selection:

| Input | SHA-256 |
|---|---|
| `backend/tests/test_del0902_candidate_mongodb.py` | `acced13727269dd3136e705018884f53df032aa4181a50f438be8d9dac23ee94` |
| `backend/tests/test_del0902_candidate_mongodb_isolation.py` | `b20bf201e5bfdfea776e74d62e06ae4965e2c78a7a3c251705b56496c7cf87e5` |
| `.github/workflows/ci.yml` | `1bb9a12613531258fdcf01afe04e168d0e0d4145451086c430577376f7acc57b` |

### Report preservation and remaining acceptance

The [Week 7 report](WEEK_07_REPORT.md) contains both complete original records,
labelled by main `c6446ab` (#153/#107) and PR `6652ea5` (#123/#105). Only heading
nesting and two main-record local link targets were adjusted: those targets now
point to the same acceptance-document anchors at immutable main source, because
this PR's older acceptance document lacks them. All source text, counts, failures,
publication corrections and original status statements otherwise survive.
Dated narrative explicitly distinguishes historical statements from current state.
This prepares the add/add resolution; it does not perform a Git integration merge
or decide the separate #155/#160 documentation proposals.

Production application/API/RBAC code, hiring decisions, dependencies and deployment
are unchanged. Synthetic fixtures only; no actual candidate data, credentials,
mailbox codes, signed URLs or provider payloads are published.

Corrected-source GitHub CI is NOT RUN: nothing has been committed or published.
The historical successful run 43879550931 belongs to `6652ea5` and cannot establish
this correction. After separately authorized publication/integration, verify the
final SHA, both CI job conclusions and actual execution of the added regression
step; coordinate any later #162 integration without losing this coverage.
Efe's independent human review remains required. Agent-assisted technical review
does not establish human approval. Record final SHA/check/review links under
#123/#105 and this week's owner evidence when publication is authorized. No Issue
is closed; #138, #89/#90/#103, #106 and #107 retain their separate acceptance gates.


Local document checks: `python3 /tmp/hiretrack-pr123-s3-evidence/validate_documents.py`
passed for both complete source records, the byte-for-byte preserved previous
verification report, six local links/anchors and balanced fences. `git diff --check`
passed. The temporary validation script/logs are outside the repository. An offline
parsed-YAML comparison passed, allowing exactly the new selection step and no
other workflow change. `git diff --quiet HEAD -- backend/app api frontend backend/requirements.txt backend/requirements.lock`
confirmed no production, API, frontend or dependency changes.

A separate read-only agent review found two report body lines beginning with
`#107/#77` and `#123 worktree HEAD` had initially been treated as headings.
Both source lines were restored; heading nesting now requires Markdown heading
syntax (`#+` followed by whitespace), and the strengthened preservation check
passed. This review correction is an AI-assisted error/correction example;
it does not change the historical facts or replace independent human review.

Final local agent-review disposition: **no actionable introduced findings remain**
after the two body-line corrections. The reviewer independently rechecked source
history preservation, workflow scope, source fingerprints, prior-report preservation
and `git diff --check`; it read the stored pytest/Behave results but did not rerun
MongoDB/Ruff or establish remote CI, AWS behavior or independent human acceptance.

Suggested PR update (draft, not posted): Correct the local candidate/MongoDB
fixture's inherited S3 configuration; add four connection-free startup regressions
and select them explicitly in the existing backend CI job. Preserve both Week 7
report histories from #123 and #153 with source attribution. Local checks: pytest
852 passed / 14 skipped; separate real-MongoDB selection 36 passed / 0 skipped;
automated BDD 47 passed / 7 skipped; Ruff/document/diff checks passed. Full BDD
retains five failures, two errored scenarios and eight undefined steps. Corrected-SHA
CI and independent human review are pending; #105 remains partial.


### Publication authorization — 16 November 2026

After reviewing the completed local implementation, Efe explicitly authorized
committing these five files, a normal fast-forward push to the existing #123
branch and monitoring the new SHA's CI. The uncommitted/unpublished statements
above describe the preceding verification checkpoint and are retained as history.
No merge, Issue update, review submission or acceptance closure is authorized.
Publication and CI outcomes will be recorded separately after they occur.


### Published correction and integration checkpoint — 16 November 2026

Published correction: [01326b8cf604877e59b608111d28d60653624d14](https://github.com/bufubro-1/HireTrack/commit/01326b8cf604877e59b608111d28d60653624d14).
The normal push updated #123's head successfully. GitHub then reported the PR
as CONFLICTING/DIRTY with no checks or workflow run at that SHA; the active
workflow had not supplied corrected-head evidence. This is not a passing CI run.

Efe explicitly authorized a separate normal merge of verified main `c6446ab`
into the task branch, preservation of both weekly histories and a normal push.
The only add/add conflict is the weekly report, resolved with the reconciled
version above. The existing main delivery checklist and DEL10 report addendum
are brought forward unchanged; no production/API/RBAC/dependency change occurs.
The new CI result will be recorded after publication. This task still does not
merge #123 into main, submit reviews, close Issues or grant acceptance.


### Corrected-source CI result — 16 November 2026

Integration commit: `3ba1b09f133f203121c371549fc582ac6ea4c6bb`; parents are correction `01326b8` and verified
main `c6446ab`. It was published normally to #123's existing branch. GitHub
subsequently reported MERGEABLE/CLEAN; #123 was not merged into main.

[CI run 43925700182](https://github.com/bufubro-1/HireTrack/actions/runs/43925700182) completed **SUCCESS** at that exact source SHA:
**Backend foundation tests** and **Frontend test, lint and build** both passed.
The added **Candidate MongoDB fixture isolation** step ran successfully with
**22 passed / 2 skipped**; its skips are the two deliberately opt-in local-MongoDB
acceptance tests. The separately recorded real-local-MongoDB run remains
36 passed / 0 skipped and is not represented as this CI job's outcome.

After main integration, the same targeted local selection was freshly rerun:
`env -u HIRETRACK_TEST_MONGO_URI -u HIRETRACK_RUN_BROWSER_TEST -u S3_REGION -u S3_RESUME_BUCKET PYTHONDONTWRITEBYTECODE=1 /home/eeu/Masaüstü/HireTrack/backend/.venv/bin/python -m pytest tests/test_del0902_candidate_mongodb.py tests/test_del0902_candidate_mongodb_isolation.py -q -rs -p no:cacheprovider --tb=short`
returned 22 passed / 2 skipped, exit 0. The main delivery checklist and DEL10
addendum matched main byte-for-byte; integration introduced no application,
backend-test or workflow changes. Source-history/link validation and staged
`git diff --check` passed before the merge commit.

This subsequent documentation update records the successful integration-head
run. It changes no tested behavior. Independent human re-review remains required;
the PR's current review decision remains CHANGES_REQUESTED. No old review was
dismissed, thread resolved, Issue/Project updated, or acceptance checkbox closed.
Final publication-head CI is verified separately in the conversational handoff.
