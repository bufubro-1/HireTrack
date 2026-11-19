# PR #123 — MongoDB test-isolation correction

Date: 16 November 2026. Owner: Umut / @umuterginkaya.
Tracking: [PR #123](https://github.com/bufubro-1/HireTrack/pull/123),
[#105 / DEL-09-02](https://github.com/bufubro-1/HireTrack/issues/105), parent #76;
candidate-access persistence and NFR-04. This follows Efe's 16 November
CHANGES_REQUESTED review against `a047e768cf2d1bc6742d25c8012c46af30de3798`.

## Change and source identity

The candidate-access MongoDB helper now rejects commas in `parsed.netloc`
before constructing MongoClient or passing settings to create_app. All
multi-host URIs are rejected, including all-local lists. Existing single-loopback
hosts, credential/query/path/fragment restrictions and absent-opt-in skip remain.
This corrects a test-isolation boundary; no production API or RBAC change.

Added `test_del0902_candidate_mongodb_isolation.py`: eleven rejected URI cases,
six single-loopback controls and one missing-opt-in check. Invalid inputs use
fail-fast mocks for both client factories and perform no network connection.
Local controls check settings, synthetic database selection, ping and close.

Corrected test inputs, identified by Git blob hashes:

- `backend/tests/test_del0902_candidate_mongodb.py`:
  `23ba2652b0aab6188133cc4efa5ffd3faf568abe`.
- `backend/tests/test_del0902_candidate_mongodb_isolation.py`:
  `943575e75088e1056f220caa2e572b8e2ca8957a`.

Existing task HEAD was `a047e768cf2d1bc6742d25c8012c46af30de3798`.
Live main was read through the GitHub API as
`0b75b4b0b82faaeefbdc0d0b2d104e3de29099c7`; the existing local object matches
and is an ancestor of task HEAD. No fetch, checkout, worktree/branch creation or
merge was needed. The earlier two BDD corrections remain unchanged.

## Fresh verification

Existing Windows Python 3.14.0 / pytest 9.2.0, task `backend/` directory:

```powershell
python -B -m pytest tests/test_del0902_candidate_mongodb_isolation.py -q --tb=short -p no:cacheprovider
```

RED before the helper change: **4 failed / 14 passed**, exit 1. Three mixed
loopback/remote seed lists and one all-local multi-host list reached the forbidden
client factory. After the correction, selecting both candidate modules with
`-q -rs --tb=short -p no:cacheprovider`: **18 passed / 2 skipped**, exit 0.
The real-MongoDB tests skipped because opt-in was absent. No dependencies added.

Other files changed concurrently in the task tree, including a separate guard
module, scope BDD and weekly evidence. Their authorship is unverified; they were
preserved and excluded from this publication. A redundant identical comma guard
was reduced to one check. The initially shared-tree full run returned 848 passed /
14 skipped; it includes the other guard module and does not identify this change
alone. The weekly report was subsequently replaced by another process, so this
dedicated evidence record preserves the isolated source and results.

Before publication, another process created local commit `e40875b`, containing
the same helper correction plus its separate guard module and UC06 scope BDD.
That commit was not created in this follow-up. Its helper blob matches the
corrected source above. The isolated full-suite results below do not constitute
verification of that additional commit's complete diff.

For isolated verification, `git archive HEAD backend api` populated a temporary
directory, then only the two test modules identified above were copied into it.
No other pending worktree change was included. The existing Linux QA image runs
Python 3.12.16 / pytest 9.2.0; no image build/pull or dependency install occurred.

```powershell
$snapshot = 'C:/Users/Msi/AppData/Local/Temp/hiretrack-pr123-mongo-dv8d5fye'
$qaImage = 'sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779'
$mounts = @('--volume', "${snapshot}/backend/app:/workspace/backend/app:ro", '--volume', "${snapshot}/backend/tests:/workspace/backend/tests:ro", '--volume', "${snapshot}/api:/workspace/api:ro")
docker run --rm --network none --env PYTHONDONTWRITEBYTECODE=1 @mounts $qaImage python -m pytest tests -q -rs --tb=short -p no:cacheprovider
docker start hiretrack-int-baseline-mongo-1
docker run --rm --network container:hiretrack-int-baseline-mongo-1 --env PYTHONDONTWRITEBYTECODE=1 --env HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 @mounts $qaImage python -m pytest tests/test_del0902_candidate_mongodb.py tests/test_del0902_candidate_mongodb_isolation.py -q -rs --tb=short -p no:cacheprovider
docker stop hiretrack-int-baseline-mongo-1
```

| Check | Actual result | Limitation |
|---|---|---|
| Isolated full offline pytest | **836 passed / 14 skipped**, exit 0, 40.47s | Nine MongoDB, one browser and four absent-boto3 SDK cases skipped |
| Both candidate modules with real local MongoDB | **20 passed / 0 skipped**, exit 0, 1.72s | Includes both persistence/restart acceptance tests; synthetic records retained |
| `python -B -m ruff check --select E9,F63,F7,F82 --no-cache backend/tests/test_del0902_candidate_mongodb.py backend/tests/test_del0902_candidate_mongodb_isolation.py` from task root | Passed, exit 0 | Focused Python files |
| `git diff --check` | Passed, exit 0 | Existing LF/CRLF normalization notice only |

Both pytest environments emitted the existing Starlette/httpx warning. MongoDB
image: `sha256:9896df581dfd0718b7abe112f4c37598d0986c54060e4ec1384997e6503c8c71`.
The existing container binds only `127.0.0.1`, has no published ports, and was
initially stopped. It was started for this check and stopped again afterward;
no database or volume was deleted. These pre-publication results identify exact
corrected blobs; corrected commit-SHA checks must be recorded separately.

## Authorization, boundaries and review

Umut confirmed identity and explicitly authorized committing/pushing the focused
three-file correction and publishing evidence to PR #123 / Issue #105. The
dedicated report replaces the concurrently edited weekly report in that scope.
The unrelated PR-template blob remains
`393201429f31a60ee3b8d86ad5cabe0e77020799`. Other pending changes are excluded.

Synthetic records only. Production code, dependencies, CI/security controls,
server authorization and human hiring-decision boundaries are unchanged. Behave
and frontend were not rerun for this test-helper correction. Prior #86/#138,
recruiter-scope, #90, #89/#103 and #106 gates remain separate. No real cloud,
S3/SES/provider or full-product acceptance is established. #105 remains PARTIAL.

Independent human review remains required. No merge, review submission, reviewer
reassignment, thread resolution, Issue closure or acceptance-checkbox change is
authorized by this publication. Corrected SHA/check links belong in PR #123,
Issue #105 and the owner's current weekly report; this report is its supporting
verification record. Agent verification does not replace human acceptance.

## Corrected-commit verification and publication checkpoint

This follow-up created commit `c068a2041f485cfa957e012db2cf2cb70f36898e`, adding
only the connection-free isolation module and this report on top of `e40875b`.
Another process subsequently published the branch through
`03db9f0c841562a2b1b61ae1fc1e471f25ad8eb0`; the remote SHA was verified with
both GitHub PR metadata and `git ls-remote`. That process's publication was not
performed by this follow-up. No history was rewritten.

Fresh corrected-SHA checks used `git archive c068a20 backend api`, extracted to
`C:/Users/Msi/AppData/Local/Temp/hiretrack-pr123-c068a20-mf4nxbe1`, with the same
read-only mounts, Docker images and commands above. The local MongoDB pytest
selection additionally included `tests/test_candidate_mongodb_guard.py`.

- Full offline pytest: **848 passed / 14 skipped**, exit 0, 52.99s. Skip reasons
  and the existing Starlette/httpx warning are unchanged.
- Real local MongoDB candidate tests plus both connection-free guard modules:
  **32 passed / 0 skipped**, exit 0, 1.34s. The container was stopped afterward,
  preserving its synthetic databases and volume.
- From the archived `backend/`, existing Windows Python:
  `python -B -m behave tests/bdd/features/application_filters.feature --tags '@read_scope' --format progress --no-snippets --logging-level ERROR`:
  **3 scenarios passed / 7 skipped**, 9 steps passed, exit 0.
- From that same directory:
  `python -B -m ruff check --select E9,F63,F7,F82 --no-cache tests/test_del0902_candidate_mongodb.py tests/test_del0902_candidate_mongodb_isolation.py tests/test_candidate_mongodb_guard.py tests/bdd/features/steps/application_scope_steps.py`:
  passed, exit 0.

These corrected-commit results supersede the earlier isolated-candidate counts
for the combined committed backend source. Full Behave and frontend were not
rerun here; the separate UC06 report retains its own broader evidence and gates.
