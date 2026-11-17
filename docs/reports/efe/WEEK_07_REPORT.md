# Efe Emin Uzundemir — Week 7 report

**Owner:** Efe Emin Uzundemir (`@bufubro-1`)<br/>
**Period:** 16–22 November 2026<br/>
**Initial task plan:** 16 November 2026<br/>
**Last updated:** 16 November 2026

**Branch baseline:** Two focused branches start from verified GitHub/local main
`c6446ab286621f869360a0d8ad5ae706a3b617b4`: `fix/75-runtime-index-readiness`
and `fix/75-default-image-lock`. Existing branches, the main checkout's
PR-template edit and the local session export are preserved. No personal-branch
synchronization, history rewrite or main merge is included.

## Plan before implementation

| Task / requirement | Intended output | Acceptance criterion | Dependency / decision | Planned check |
|---|---|---|---|---|
| #75 / DEL-08, #84/#101/#102; FR-03/04/16/17 and candidate own-status | Read-only HTTP index checks, explicit operator preparation and runbook | Prepared runtime works without createIndex; missing/incompatible metadata refuses before writes/email; conflicts/data preserved | Emirhan's independent privilege/release review | Route/CLI regressions, isolated real MongoDB, pytest, BDD, Ruff |
| #75/#102 release reproducibility | Default Docker stage uses the existing hash-checked lock | Installed packages match the lock; non-root startup and Lambda preserved | Separate image PR and Emirhan review | Actual build, distribution/source comparison, offline startup, pip check |

Plans and target dates are not acceptance evidence. Shared Week 7 capacity and
delivery-plan work under #78 remains a separate task.

## Dated progress and outputs

| Date | Task | Actual output | Evidence | Status |
|---|---|---|---|---|
| 16 Nov | #75 runtime readiness | HTTP intake/candidate paths verify the existing five-index contract; explicit --check/--prepare command; synthetic fixture setup and regressions | [PR #158](https://github.com/bufubro-1/HireTrack/pull/158), [runtime runbook](../../operations/RUNTIME_INDEX_SETUP.md) and this report | Published; human review/acceptance pending |
| 16 Nov | #75/#102 default image | Default stage installs requirements.lock with --require-hashes; README corrected | [PR #159](https://github.com/bufubro-1/HireTrack/pull/159), code fc30bf9 | Published/build verified locally; review/deployment pending |
| 16 Nov | #75 scoped Atlas identities | Efe manually created setup/API/worker roles/users; supplied UI shows one cluster per new user | Operator-provided read-only check below | Connection/reported grants verified by operator; actual negative-operation and deployed acceptance pending |

## Test and review evidence

Results below were executed during this task before publication against the
unchanged application/test source. Publication is not an additional test run.
Environment: Python 3.12.16, Linux amd64, existing image
`hiretrack-del75-lock-check:20261116`, all 66 locked distributions present.

The complete runtime-index suite used a read-only source bind, a read-only
container filesystem with tmpfs /tmp, and the dedicated test MongoDB container's
network namespace. That MongoDB's database directory was tmpfs. No Atlas or
existing local application database was used by mutating tests.

```sh
docker run --rm --network container:hiretrack-75-index-tests-20261116 --read-only --tmpfs /tmp:rw,nosuid,nodev --mount type=bind,source=/home/eeu/.codex/worktrees/5551/HireTrack,target=/source,readonly --workdir /source/backend --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONPATH=/source/backend --env HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 hiretrack-del75-lock-check:20261116 python -m pytest tests -q -rs -p no:cacheprovider --tb=short
```

**Result: 852 passed, 1 browser opt-in skipped, 3 deprecation warnings**, exit 0.
Real local MongoDB and locked AWS SDK tests ran. Storage/email/provider doubles
remain explicit; this is not full cloud acceptance. The dedicated test MongoDB
was stopped afterward, discarding its tmpfs data; the existing local MongoDB
service was preserved.

The following commands used the same source bind/workdir and bytecode settings,
with `--network none` and without the MongoDB opt-in variable:

| Date | Command / check | Actual result | Limit |
|---|---|---|---|
| 16 Nov | python -m behave tests/bdd/features --tags @automated --format progress --no-snippets | 21 scenarios passed / 26 skipped, exit 0 | Actual CI tag selection only |
| 16 Nov | python -m behave tests/bdd/features --format progress --no-snippets | 21 passed / 26 error; 80 undefined steps, exit 1 | Existing incomplete BDD coverage remains open |
| 16 Nov | python -m ruff check --no-cache --select E9,F63,F7,F82 app tests | PASS | Existing CI rule selection |
| 16 Nov | git diff --check in both task worktrees | PASS | Whitespace only |
| 16 Nov | Separate read-only agent review of both complete code diffs and new runtime/runbook files | No new actionable findings | Does not replace independent human approval |

The earlier review identified acceptance of TTL metadata on the user email
index. Two CLI-mode regressions reproduced it before correction; the final
code rejects the metadata without repairing/removing the index or its data.
Explicit simple collation also preserves the existing email-index contract on
collections with a non-simple default; the real MongoDB regression exercises it.

### Default-image checks on its separate branch

```sh
DOCKER_BUILDKIT=0 docker build --tag hiretrack-del75-lock-check:20261116 backend
docker image inspect hiretrack-del75-lock-check:20261116 --format '{{.Id}} {{.Architecture}} {{.Os}} user={{.Config.User}}'
docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev hiretrack-del75-lock-check:20261116 python -m pip check
```

All passed. The resumed classic-builder build reused the earlier authorized
build's cached layers; no Buildx installation or fresh download is claimed.
Local image ID: `sha256:a6cc38d82ed117f7628f54bba5ce64c5261f856393e5c25091ebd87ed11ec85c`,
Linux amd64, Python 3.12.16, user app. This is not a registry/deployment digest.

A network-disabled/read-only container compared importlib.metadata distributions
to all pinned lock entries: 66 match; pip is the only extra distribution. All
application Python files matched the separate Docker branch. Non-root and
absence of /app/.env assertions passed. TestClient with explicit absent
database/storage configuration returned /v1 200 and /v1/health 200 with
degraded/not_configured, matching the existing health contract. The full pytest
result above belongs to the runtime-index source using these dependencies;
it is not a full-suite run of the separate Docker branch or a deployed release.

### Operator-provided Atlas evidence

Efe ran `/tmp/hiretrack-check-atlas-accounts.py` in his own terminal using the
existing backend virtualenv. Passwords were entered invisibly, not supplied in
chat or written to evidence. The helper performed only ping and
connectionStatus(showPrivileges=true) against the configured destination, with
TLS verification. This is supplied operator evidence, not an agent-executed
live check or independent acceptance.

| Account | TLS / authenticated identity / assigned role | Missing / unexpected effective grants | Result |
|---|---|---|---|
| hiretrack_setup | verified / matches / matches | 0 / 0 | PASS |
| hiretrack_api | verified / matches / matches | 0 / 0 | PASS |
| hiretrack_worker | verified / matches / matches | 0 / 0 | PASS |

Setup has find on internal_users and listIndexes/createIndex on the four
collections in the five-index manifest. API has find/insert/update on
internal_users, job_requisitions, applications, candidate_access and
candidate_access_limits; listIndexes on those except job_requisitions; and
find on ai_assessments. Worker has find/update on applications, find on
job_requisitions and insert on ai_assessments. No broad role was assigned to
these new accounts. The setup account is index-only: initial administrator
insertion is not granted by this manifest.

## Carryover, blockers and decisions

| Topic | Owner | Next action | Tracking |
|---|---|---|---|
| Independent code/privilege review | Emirhan | Review both PRs, operator/runtime ordering and actual permitted/denied operations | #75/#101/#102 |
| Runtime secret delivery | Emirhan with Efe | Confirm current Parameter Store SecureString design versus historical Secrets Manager; provide exact non-secret references/versions, scoped IAM/KMS, startup/restart/rotation and shared-host limitations | #101/#102, [current proposal](../../../infra/aws/README.md#secret-delivery-proposal) |
| Safe API credential cutover | Efe/Emirhan | Include reviewed index fix in selected source before using the no-createIndex API identity; preserve working access until verified | #75 |
| Worker setup/enablement | Emirhan/Kaan/Efe | Reconcile separate ai_assessments(application_id) controlled setup, actual grants and existing runtime/provider/cleanup gates; keep worker disabled | #75/#98/#142/#146 |
| Integrated application acceptance | Umut/component owners | Reconcile #123 fixtures/#154 SES composition on pinned source; verify real operation denials and same-release HTTPS/cloud journeys | #105/#106 |

Creating Atlas accounts and reading reported grants does not implement AWS
secret delivery or prove IAM/container isolation. No secret was uploaded to
AWS in this task. Account/role changes were manual operator actions; code PRs
do not perform live provisioning. No worker enablement, deployment, acceptance
checkbox change, Issue closure or merge is included. AI hiring decisions remain
human-controlled; no raw candidate/provider content is added.

## PR and main integration

**PRs:** [#158](https://github.com/bufubro-1/HireTrack/pull/158), code
`7f05c498cc24231780a123c596b71b3e322193d6`; [#159](https://github.com/bufubro-1/HireTrack/pull/159),
`fc30bf9f308ca9088419b55ed1ad9beb2ba9ee11`. Efe explicitly authorized commit,
push and PR creation and asked that the secret-delivery questions be put to
Emirhan in the PR; they are in #158. This follow-up records publication links
only and changes no tested application/test source.<br/>
**Human review:** @Emoli22 review requests on both PRs were verified after
creation; actual human review is pending. Initial CI runs started; final source
and check results are tracked on the PRs, not presumed successful here.<br/>
**Main merge:** Not performed or authorized by PR publication.<br/>
**Acceptance evidence:** Keep code/review/release evidence under #75/#102 and
independent cloud acceptance under #106. No course deliverable is closed here.

## 17 November 2026 — Hidden-index correction and reviewed-source integration

**Tracking:** #158 / #75, runtime handoff #102; requirement: fail-closed runtime
index readiness without runtime DDL. Efe explicitly requested the hidden-index
correction and integration of #159, #151 and #158. This does not authorize cloud
execution or remove the #89/#90 implementation holds.

**Source:** hidden-index fix `6b23b76ce927ba15759a9b9f0ecf1abdc56e44b8`;
integrated application/test source `5715c263559513daf142974a63f7d6f1f5298ff9`.
The latter preserves the fix and merges verified main
`5bd493d3844ad3c8560a14da3b7fb94ac2bbb8ad`, including #154's candidate SES
composition, #150 scope guidance, #159's locked default image and #151's
decision-only notification handoff.

### Change and preservation

Runtime index matching now rejects `hidden: true`. The candidate route returns
503/no-store before rate reservations, candidate-access writes or email; visible
indexes remain accepted. A parametrized HTTP regression covers both states in
the existing CI-selected UC02 module. No index is automatically unhidden,
created, dropped or repaired by this change.

The main integration had two additive conflicts: the UC02 test module and the
documentation index. Both sections and links were retained. A Python AST check
verified that all 86 top-level test/helper definitions match their respective
parents without duplicate names. Main's `app/main.py` and
`tests/candidate_access_support.py` remain byte-identical to the imported source.
Existing historical report content and the original checkout's unrelated
PR-template edit were not rewritten.

### Fresh commands and results

Host verification used the existing Python 3.14.9 virtualenv, with no dependency
installation. From this worktree's `backend/`, the pytest/Behave prefix was:

```sh
env -u HIRETRACK_TEST_MONGO_URI -u HIRETRACK_RUN_BROWSER_TEST -u S3_REGION -u S3_RESUME_BUCKET AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 /home/eeu/Masaüstü/HireTrack/backend/.venv/bin/python
```

| Command after the prefix | Actual outcome |
|---|---|
| `-m pytest tests/requirements/test_uc02_applications.py -k candidate_readiness_rejects_hidden_token_index -q -p no:cacheprovider --tb=short`, before fix | 1 passed / 1 failed: hidden case incorrectly returned 202 instead of 503 |
| `-m pytest tests/requirements/test_uc02_applications.py -q -rs -p no:cacheprovider --tb=short`, after fix, before main integration | 107 passed / 1 opt-in MongoDB skip |
| `-m pytest tests -q -rs -p no:cacheprovider --tb=short`, before main integration | 842 passed / 13 skipped |
| Same full pytest command, integrated source | 873 passed / 16 skipped: ten MongoDB opt-ins, one browser opt-in, five absent-boto3 SDK cases |
| `-m behave tests/bdd/features --tags @automated --format progress --no-snippets --logging-level ERROR`, integrated source | 21 scenarios passed / 26 skipped, exit 0 |
| `-m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR`, integrated source | 21 passed / 26 error, 80 undefined steps, exit 1; existing incomplete BDD coverage remains separate |

`env PYTHONDONTWRITEBYTECODE=1 /home/eeu/Masaüstü/HireTrack/backend/.venv/bin/python -m ruff check --no-cache --select E9,F63,F7,F82 app tests`
passed. `git diff --check`, `git diff --cached --check` and
`git diff --check origin/main HEAD` passed at their recorded stages.

A dedicated MongoDB container used the already available
`sha256:8bb4442761a63a8dda452744082cdac9644b429807eb977b42324a63cef59ca4`
image, no external network, loopback binding and tmpfs data/config directories.
The full locked-environment verification command was:

```sh
docker run --rm --pull never --network container:hiretrack-pr158-check-20261117 --read-only --tmpfs /tmp:rw,nosuid,nodev --mount type=bind,source=/home/eeu/.codex/worktrees/5551/HireTrack,target=/source,readonly --workdir /source/backend --env PYTHONPATH=/source/backend --env PYTHONDONTWRITEBYTECODE=1 --env AWS_EC2_METADATA_DISABLED=true --env HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 sha256:a6cc38d82ed117f7628f54bba5ce64c5261f856393e5c25091ebd87ed11ec85c python -m pytest tests -q -rs -p no:cacheprovider --tb=short
```

**Actual result: 888 passed / 1 skipped, exit 0**; only browser opt-in skipped.
This reuses the existing Python 3.12.16 hash-locked image; no image build/pull or
package installation occurred. Three existing deprecation warnings remain.

The initial container attempt mounted only backend at /review; it stopped with
nine collection errors because /api/openapi.yaml was outside that mount.
The corrected complete source layout above passed without any product-code
workaround. These failed harness results are not hidden or counted as passes.

A separate synthetic real-MongoDB probe created the approved indexes, applied
`collMod` with `hidden: true` to `ix_candidate_read_hash`, confirmed runtime
verification raises `RuntimeIndexError`, then set `hidden: false` and verified
readiness succeeds. The probe and all database mutations were confined to the
task-owned temporary container; no Atlas or existing database was contacted.

### Review, publication and acceptance boundaries

Emirhan's recorded approval covers original head `46d0cfb`; his optional
hidden-index suggestion is now implemented. No fresh Emirhan review of the new
head is claimed. Separate read-only agent review found no actionable defect in
the fix or the integrated conflict resolution; it supplements human review.
Current GitHub approval/check state must still be verified before merge.

#159 merged as `066234ef04b710af710b541f3508f0c5502b02d1`; #151 merged as
`5bd493d3844ad3c8560a14da3b7fb94ac2bbb8ad`. Their reviewed heads and successful
CI were rechecked before normal merge; branches were preserved. Main protection
and rules APIs returned 403 and remain UNVERIFIED. No bypass/admin-merge option
was used.

This addendum records local evidence before publishing the updated #158 source.
The resulting publication SHA, actual CI and merge outcome belong in #158/#75/#102;
they are not presumed successful here. Live Atlas privilege denials, HTTPS/cloud
release, real SES/mailbox, worker enablement and independent #106 acceptance
remain unverified/separate. No hiring authority, dependency versions, CI/security
controls, acceptance checkboxes, Issue status or cloud resources are changed by
this correction. Sanitized synthetic fixtures only; no raw candidate content,
secret values or provider payloads enter this report.

