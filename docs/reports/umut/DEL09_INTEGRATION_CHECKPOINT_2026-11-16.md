# DEL-09 — Local integration and frontend stability checkpoint

**Date:** 16 November 2026 · **Owner:** Umut / `@umuterginkaya`.<br/>
**Tracking:** #105/#123, parent #76; UMU-01/02 and BAR-04.<br/>
**Status:** Local integration evidence only; #105 PARTIAL, #106 BLOCKED/UNVERIFIED, #76 OPEN.

**Latest publication-source check:** The authorized #123/main integration at
`6e06962` was freshly tested separately from the #138 trial candidate. Its actual
results and retained failures are recorded in the final section below. The 948-case
trial result must not be represented as this PR's publication-source result.

## Change and requirements

The default frontend test command intermittently exceeds Vitest's existing
five-second per-test limit on the inspected 8-CPU / approximately 3.8-GiB Docker
runner. Bound concurrent jsdom execution to two workers in `frontend/vite.config.ts`.
The normal `pnpm test` command now uses that setting. All 95 tests, assertions,
five-second timeouts and file isolation remain; files can still run concurrently.
Application code, dependencies, lockfiles, CI workflow and security controls do
not change. Independent frontend/PM review remains necessary.

Related requirements are UC01-UC08 and NFR03-08. This change improves test-runner
reliability; it does not establish production performance, real-service correctness
or course acceptance. A serial diagnostic pass alone is not used as resolution.

## Exact source and candidate construction

The tests used a temporary, uncommitted integration candidate, not a deployed or
merged release:

| Input | Exact source |
|---|---|
| Verified main, including candidate-code runtime #154 | `4cba2555a1765c7769aa5d45432c34c12f78ce5f` |
| Reviewed pagination implementation #138 | `59560727b20005b4217ab10ba2aaee067726a73d` |
| QA coverage and S3-isolation correction #123 | `601eb9a5bdebaa8d94edca81ea56dad83667268c` |
| Shared merge base for both pending PR inputs | `c6446ab286621f869360a0d8ad5ae706a3b617b4` |
| Local frontend-only addition after baseline reproduction | `maxWorkers: 2` in the existing Vitest configuration |

Exact source archives/content came through GitHub's read APIs. Only backend and
OpenAPI deltas were applied to the main copy using three-way file merges. The
single additive conflict in `test_uc02_applications.py` was resolved by retaining
both #154's runtime tests and #123's independent candidate privacy/expiry test;
no assertion was removed. No pending CI or decision-document delta was applied.
The candidate manifest records source paths and hashes outside the repository.

Main subsequently advanced to `f5d5d8a1cbd84e6799115999834a9c7ce8d8d83b`
through #150. The compare API showed only three documentation files changed;
no test is represented as a fresh execution of that later SHA. #138 and #123
remain separate pending integrations and require their own reviews.

## Environment and isolation

- Reused existing image `hiretrack-int-runner:local`, ID
  `sha256:58e8d873f0f0cbf548a79351533fabc55d92edd508f4448ac083007f301e1779`.
  Python 3.12.16, Node 22.13.0, pnpm 11.28.5, Vitest 3.2.7.
- The existing frontend package and lockfile matched the candidate after newline
  normalization. Installed dependencies were reused in disposable test copies;
  frontend containers had network access disabled. pnpm reported the dependency
  tree already up to date. No dependency manifests or lockfiles changed.
- Backend checks used a dedicated synthetic MongoDB 7.0 container with tmpfs
  storage. The runner shared only that task container's network namespace and
  used `mongodb://127.0.0.1:27017`. Existing services/databases were untouched;
  the dedicated task MongoDB was stopped after each run.
- `PYTHONDONTWRITEBYTECODE=1`; pytest cache disabled; inherited S3 settings and
  browser opt-in absent except for the explicitly named browser execution.
- SDK-dependent checks still skip because boto3 is absent in this local runner.
  This is not a fresh installation or verification of the current backend lock.

## Actual commands and results

Python commands ran from the candidate's `backend/`; pnpm commands from its
`frontend/`. Each row is a separate execution, not a combined fictional pass.

| Command / configuration | Actual result | Boundary |
|---|---|---|
| `python -m pytest tests -q -rs --tb=short -p no:cacheprovider` with local MongoDB | **948 passed / 6 skipped**, exit 0 | 45.22 s pytest time; skips: one browser opt-in and five missing-boto3 cases |
| Same full pytest selection during frontend contention control | **948 passed / 6 skipped**, exit 0 | Separate 43.18 s run; same explicit skips |
| `python -m behave tests/bdd/features --format progress --no-snippets --logging-level ERROR` | **52 scenarios passed / 2 error; 8 undefined steps**, exit 1 | Remaining errors: outbound notification content and retry; #90 |
| Same Behave command with `--tags @automated` | **47 passed / 7 skipped**, exit 0 | Selected coverage only; positive pagination cases remain outside that selection |
| `HIRETRACK_RUN_BROWSER_TEST=1 python -m pytest tests/e2e/test_recruitment_browser.py -q -rs --tb=short -p no:cacheprovider` | **1 passed / 0 skipped**, exit 0 | Real Chromium/API/local-MongoDB requisition create/publish/public-read journey; not cloud acceptance |
| Baseline default `pnpm test`, while backend checks also ran | **91 passed / 4 failed**, exit 1 | Four 5,000-ms timeouts in JobManagement/LiveUsers |
| Baseline `pnpm test --maxWorkers=1 --no-file-parallelism` | **95 passed**, exit 0 | Diagnostic only |
| Baseline default `pnpm test`, with backend checks finished | **95 passed**, exit 0 | Confirms intermittent/load-sensitive behavior; does not erase the failed run |
| Updated default `pnpm test`, three consecutive executions | **95 passed** in each execution, all exit 0 | Vitest durations 24.85 s, 42.09 s and 24.66 s; no CLI worker override |
| Updated default `pnpm test`, concurrent with complete backend pytest | **95 passed**, exit 0 | 23.02 s Vitest time, while backend separately passed 948/6 |
| `pnpm lint`; `pnpm build` with the updated configuration | Both exit 0 | Fresh lint/type-check/production build, no deployment |

One existing Starlette/httpx deprecation warning remains. An initial harness
attempt omitted the candidate's `api/` directory and produced ten pytest
collection errors. That setup error is retained in the raw log; it is not a
product failure. The complete API tree was copied before the successful runs.
No assertions or implementation were changed to obtain the backend results.

## Diagnosis and remaining gaps

The baseline failures disappear in the serial diagnostic and in one unloaded
baseline run. Three updated default runs and the updated contention run pass.
This supports resource contention as the failure mechanism and two concurrent
jsdom workers as a proportionate mitigation. It is not proof that no timing
failure can occur on any machine. Review the runner change with Barkin and Efe;
do not increase timeouts or weaken tests merely to obtain green output.

The five earlier positive-filter/pagination BDD failures are no longer reproduced
when #138 is included. This supports that integration candidate only; do not mark
the unmerged implementation or frontend #63/#111 acceptance complete. #147's
mixed-host worker-test URI finding remains open; unsafe real-MongoDB execution
of that source was not attempted.

Actual line/branch coverage is **NOT MEASURED**: neither coverage.py/pytest-cov nor
a configured frontend coverage provider was available in the reused runner.
Test counts are not code-coverage percentages. Record a separately approved tool
and reproducible measurement before completing UMU-01's quantitative evidence.

#90 needs its reviewed dispatcher before outbound content/retry acceptance can
be implemented meaningfully. #89 canonical audit and #103 security/penetration,
Sonar and performance inputs remain separate. #106 still lacks a verified
same-release HTTPS origin, source/image identities, readiness, secure synthetic
access and permitted interruption-test scope from Emirhan/Efe. No cloud case,
real mailbox send, provider call, live authorization or final freeze was tested.

## Review and handoff

The local task change is the bounded test configuration plus dated QA evidence
and report pointers. The existing PR-template edit is excluded and preserved.
Existing reports and historical results remain intact. No Git refs, review
states, Issues, acceptance checkboxes, cloud resources or hiring states changed.
No commit, push, merge, cleanup or external submission is implied.

The existing #105 worktree is behind the remote #123 source. Before authorized
publication, preserve both histories, integrate the current branch/main, retain
both appended candidate test groups and rerun checks affected by that resolution.
Independent human review from Efe and frontend review from Barkin are required.
Actual review/check evidence belongs in #123/#105 and the current Week 7 report;
cloud evidence belongs in #106 and the English testing report before 22 November.

## Authorized branch integration and publication-source checks

After Umut explicitly authorized fetch, history-preserving integration, commit,
push and review requests, the five-file change was committed as `7a6961b` on
the existing `feature/105-acceptance-coverage` branch. Remote #123 `601eb9a` was
merged as `00f5a6a`; verified main `f5d5d8a` was merged as
`6e06962ff385b7a8a15e2d17741d1cc5a6695e08`. Both complete histories are ancestors;
no rebase or force-push is used. The remote weekly report is preserved as an
unchanged prefix before this task's appendix, and both appended test groups
were retained with no duplicate function definitions.

The following checks ran from an archive of that exact merged source, using
the same existing isolated runner and dedicated MongoDB described above.
**This source does not contain unmerged #138.**

| Actual command | Fresh merged-source result |
|---|---|
| `python -m pytest tests -q -rs --tb=short -p no:cacheprovider` | **894 passed / 6 skipped**, exit 0; 43.57 s pytest time |
| Full Behave command above | **47 passed / 5 failed / 2 error; 8 undefined steps**, exit 1 |
| Behave with `--tags @automated` | **47 passed / 7 skipped**, exit 0 |
| Separate opt-in real Chromium/API/MongoDB command above | **1 passed / 0 skipped**, exit 0 |
| `python -m ruff check --no-cache --select E9,F63,F7,F82 app tests` | Passed, exit 0 |
| Default `pnpm test` with the committed two-worker setting | **95 passed**, exit 0; 24.86 s Vitest time |
| `pnpm lint`; `pnpm build` | Both passed, exit 0 |

The six pytest skips remain one separately executed browser opt-in and five
missing-boto3 cases. The five BDD failures are the retained positive pagination,
filter, scope-before-pagination and page-audit expectations pending #138; the
two errors/eight undefined steps remain outbound notification content/retry.
They were not skipped, weakened or relabeled as passing. These known full-BDD
gaps preclude full-product acceptance even if selected CI succeeds.

Static comparison against merged main confirmed no changes to `backend/app`,
`api/openapi.yaml` or `frontend/src`. SHA-256 checks confirmed both original
worktrees' pre-existing PR-template edits remained byte-identical. Documentation
links/fences, whitespace and the task patch were checked separately. No new
dependency, workflow/security-control change or live operation was introduced.

This documentation follow-up records exact tested source rather than retesting
unchanged code merely to add prose. Final publication-head CI/review links are
recorded in #123. Efe/Barkin review, #138 integration, #89/#90/#103/#106 evidence,
quantitative coverage and independent human acceptance remain open. This branch
integration is not a merge into main, deployment or course submission.
