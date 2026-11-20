# PR #123 — Main integration and review follow-up, 17 November 2026

Owner: Umut / @umuterginkaya. Tracking: #105 / DEL-09-02, parent #76.
Requirements: UC-02/05/06/08, FR-16 and NFR-04/05. This is implementation and
verification evidence, not independent acceptance or a remediation audit.

## Source and correction

The user explicitly authorized fetch, isolated worktree/branch operation,
history-preserving main integration, commits/push and the PR-description update.
Starting PR source: `d8565b917d3e236d0f466b31720ca37938eb7d3f`.
Verified and integrated main: `f60af5c3faa2b173cdba450d7bf9956ddae34fc6`.
Worktree: `HireTrack-123-followup`; local branch: `fix/123-review-integration`.
The existing `HireTrack` and `HireTrack-105` worktrees were not switched or edited.

The only textual merge conflict was in
`backend/tests/requirements/test_uc02_applications.py`: both branches appended
independent tests at the same location. Both groups were retained. An AST
comparison verified every top-level function/class from both parent versions
remains identical: 71 definitions from the PR and 86 from main, zero missing or
changed definitions. Both Week 7 evidence histories remain intact.

Main's request paths now verify pre-existing runtime indexes. The independent
local-MongoDB fixture did not prepare candidate indexes, so its two real-MongoDB
cases failed after integration: one expected 202 but received 503; the other
received no captured code. A new connection-free index-readiness regression also
failed with `RuntimeIndexError` before the fix. The fixture now calls the existing
`prepare_candidate_indexes` operator helper for its own randomly named synthetic
database before yielding it. The new regression verifies the required indexes and
empty candidate/application collections. Existing single-loopback mock controls
also assert preparation receives the selected database.

There is no production-code change relative to integrated main. No test assertion
was weakened, and the mixed-seed rejection, explicit S3 disablement, blocked SDK
factory regressions and separate content-privacy/retry requirements remain.
No dependency, lockfile or new CI/security change was introduced in this follow-up.
The existing PR already adds the isolation CI selection and Vitest `maxWorkers: 2`;
the refreshed PR description explicitly includes both changes.

## Fresh verification

Existing Windows Python 3.14.0 / pytest 9.2.0 was reused; no installation.
For local backend commands, PowerShell set `PYTHONDONTWRITEBYTECODE=1` and
`AWS_EC2_METADATA_DISABLED=true`, and removed `HIRETRACK_TEST_MONGO_URI`,
`HIRETRACK_RUN_BROWSER_TEST`, `S3_REGION` and `S3_RESUME_BUCKET` from that process.
Interpreter: `C:/Users/Msi/Desktop/HireTrack/backend/.venv/Scripts/python.exe`.
Working directory: the follow-up worktree's `backend/`.

| Command after the interpreter | Actual outcome |
|---|---|
| `-m pytest tests -q -rs -p no:cacheprovider --tb=short`, before fixture correction | 908 passed / 18 skipped, exit 0; opted-out real-MongoDB tests did not expose the fixture mismatch |
| `-m pytest tests/test_del0902_candidate_mongodb_isolation.py -k prepares_required_indexes -q -p no:cacheprovider --tb=short`, before fix | 1 failed / 22 deselected; missing candidate indexes |
| `-m pytest tests/test_del0902_candidate_mongodb_isolation.py tests/test_candidate_mongodb_guard.py -q -rs -p no:cacheprovider --tb=short`, after fix | 35 passed, exit 0 |
| `-m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | 47 passed / 5 failed / 2 error, eight undefined steps; exit 1 |
| `-m behave tests/bdd/features --tags @automated --format progress --no-snippets --logging-level ERROR` | 47 passed / 7 skipped, exit 0 |
| `-m ruff check --no-cache --select E9,F63,F7,F82 app tests` | PASS, exit 0 |

The full BDD failures remain the five job/state filtering, complete pagination and
administrator page-audit cases awaiting #138. The two errors/eight undefined steps
retain actual outbound-message content and retry requirements under #90. Full BDD
is not accepted merely because the selected expression passes.

### Isolated real MongoDB

Reused images, without build, pull or package installation:

- MongoDB: `sha256:9896df581dfd0718b7abe112f4c37598d0986c54060e4ec1384997e6503c8c71`.
- Runner: `sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`;
  Python 3.12.16 / pytest 9.2.0. This existing image is not claimed to match CI's
  hash-locked dependency environment and lacks boto3.

```powershell
docker run -d --pull never --network none --read-only --tmpfs /data/db:rw,nosuid,nodev --tmpfs /data/configdb:rw,nosuid,nodev --tmpfs /tmp:rw,nosuid,nodev --name hiretrack-pr123-followup-mongo mongo:7.0 --bind_ip 127.0.0.1
docker run --rm --pull never --network container:hiretrack-pr123-followup-mongo --read-only --tmpfs /tmp:rw,nosuid,nodev --mount type=bind,source=C:/Users/Msi/Desktop/HireTrack-123-followup,target=/source,readonly --workdir /source/backend --env PYTHONPATH=/source/backend --env PYTHONDONTWRITEBYTECODE=1 --env AWS_EC2_METADATA_DISABLED=true --env HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 --entrypoint python hiretrack-int-runner:local -m pytest tests -q -rs -p no:cacheprovider --tb=short
```

Actual corrected-source full result: **921 passed / 6 skipped**, exit 0, 53.48s.
Skips: one browser opt-in and five absent-boto3 SDK cases. Five warnings
concern Starlette/httpx and mongomock datetime deprecations.
The same runner prefix selecting
`tests/test_del0902_candidate_mongodb.py tests/test_del0902_candidate_mongodb_isolation.py tests/test_candidate_mongodb_guard.py`
passed **37 / 0 skipped** after correction. The real-MongoDB-only two-case selection
failed **2 / 0 skipped** before correction. Only synthetic fixture data was used.
The MongoDB container had network mode `none`, no host port bindings and tmpfs
storage. The runner shared only that container's network namespace. No Atlas,
existing MongoDB, S3, SES or provider connection was performed.

## Review and publication boundaries

The PM's [17 November COMMENT review](https://github.com/bufubro-1/HireTrack/pull/123#pullrequestreview-5933620841)
states the earlier MongoDB/S3/BDD requests were addressed at code/test level.
It is not approval and does not dismiss historical CHANGES_REQUESTED reviews.
Independent review of this integrated source is still required. The publication
SHA, resulting head CI and refreshed description belong in #123; this report and
the dated owner-report addendum provide review evidence for #105.

Frontend dependencies were unavailable in this worktree, so no fresh local
frontend result is claimed. Publication CI must verify frontend tests/lint/build
and the existing backend selections on the resulting SHA. Real browser/cloud,
SDK/provider, deployed performance/security and PDF-rendering acceptance were not
performed. Preserve #138, #89/#90/#103 and #106 gates; #105 remains PARTIAL.

Source/API/RBAC and human hiring authority are unchanged relative to main.
No review approval/dismissal, thread resolution, Issue/Project/checkbox closure,
main-branch merge, deployment or external submission is authorized or performed.
Existing PR-template edits are excluded from staging and publication; both
original worktrees' template SHA-256 values were recorded before integration.
