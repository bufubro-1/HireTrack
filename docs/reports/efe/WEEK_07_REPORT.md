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
