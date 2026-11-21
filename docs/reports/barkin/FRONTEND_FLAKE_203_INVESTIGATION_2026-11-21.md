# Frontend flake investigation — Issue #203

Date: 21 November 2026 (Europe/Istanbul)
Owner: Barkın Yılmaz (`@magicontroll`)
Tracking: https://github.com/bufubro-1/HireTrack/issues/203
Status: NOT REPRODUCED; root cause UNVERIFIED; issue remains OPEN.

## Scope and outcome

Investigated the intermittent `LiveInterviews.test.tsx` partial four-criterion scorecard test and `LiveUsers.test.tsx` account-creation test. No test or production changes were made because neither reported failure was reproduced. Ten consecutive full Linux suite runs passed on the unchanged baseline. This is investigation evidence, not proof of a fix or acceptance of #203.

The separate static review of PR #202 was published as COMMENT, without approval or merge, at the contributor's explicit direction: https://github.com/bufubro-1/HireTrack/pull/202#pullrequestreview-6006612696. The exact PR head was not tested by that review.

## Source and environment

- Fetched and pinned `origin/main`: `ade32766a416bf8c1fc46080f2d8855d4bd1ce85`.
- Isolated worktree branch: `fix/203-frontend-test-flakes`.
- The following comparison returned exit 0 with no differences against the issue's reported baseline: `git diff 212899348d64389316d9f2e375270e72a0c41433 HEAD --exit-code -- frontend/src frontend/package.json frontend/pnpm-lock.yaml frontend/vite.config.ts`.
- Linux image: `node:22.13.0-slim`, downloaded digest `sha256:f5a0871ab03b035c58bdb3007c3d177b001c2145c18e81817b71624dcf7d8bff`.
- Node `v22.13.0`; pnpm `11.28.5`; Vitest `3.2.7`; Docker CPU quota `--cpus=2`, verified `cpu.max = 200000 100000`.
- Frontend source was mounted read-only and copied into `/app`. Dependencies were installed inside the disposable container from the existing lockfile; no repository dependency, lockfile, CI, or security setting was changed.
- Setup limitation: `pnpm install --frozen-lockfile` populated dependencies but exited 1 with `ERR_PNPM_IGNORED_BUILDS` for esbuild. No build-script policy was bypassed. Direct Node invocations subsequently passed tests, lint, and build. This is not a clean pnpm installation claim.
- Synthetic fixtures and mocked API only; no live backend, browser acceptance, cloud, or candidate records were exercised.

## Fresh verification

Commands below ran in container `/app`, unless specified otherwise.

1. `pnpm exec vitest run`: 14 files, 164 tests passed; exit 0. pnpm warned that its pre-run dependency verification encountered the esbuild policy above.
2. Ten consecutive runs used the following command through `docker exec -w /app hiretrack-203-tests sh -c`, preserving stdout and stderr for each run and stopping on any nonzero exit:

```sh
for n in 1 2 3 4 5 6 7 8 9 10; do
  echo BASELINE_RUN_$n
  node node_modules/vitest/vitest.mjs run > /tmp/baseline-$n.log 2>&1
  result=$?
  tail -n 7 /tmp/baseline-$n.log
  if [ $result -ne 0 ]; then
    cat /tmp/baseline-$n.log
    exit $result
  fi
done
```

| Run | Files passed | Tests passed | Duration |
| --- | --- | --- | --- |
| 1 | 14/14 | 164/164 | 18.65s |
| 2 | 14/14 | 164/164 | 18.51s |
| 3 | 14/14 | 164/164 | 18.74s |
| 4 | 14/14 | 164/164 | 18.38s |
| 5 | 14/14 | 164/164 | 18.55s |
| 6 | 14/14 | 164/164 | 18.89s |
| 7 | 14/14 | 164/164 | 18.56s |
| 8 | 14/14 | 164/164 | 28.90s |
| 9 | 14/14 | 164/164 | 20.20s |
| 10 | 14/14 | 164/164 | 19.01s |

All ten runs exited 0, with no reported unhandled errors. Runs 8–9 overlapped some lint/build work in the same CPU-limited container; this adds contention but is not a calibrated sustained-load benchmark.

3. `node node_modules/eslint/bin/eslint.js .`: exit 0, no findings.
4. `node node_modules/typescript/bin/tsc -b && node node_modules/vite/bin/vite.js build`: exit 0, 1677 modules transformed.
5. Windows supplementary baseline: `node node_modules/vitest/vitest.mjs run --no-cache --configLoader runner --reporter=verbose` with parent process affinity restricted to two logical CPUs: 164/164 passed, exit 0. A supplementary run with `--maxWorkers=8` on those CPUs also passed 164/164. Windows Node was `v24.22.3`; these runs are separate from the Linux/CI-version evidence.

## Historical evidence and remaining work

- Read CI run `44789467931`, attempt 1. It passed both #203 tests and failed on the unhandled 401 rejection in `LiveApplications.test.tsx` addressed separately by #202. That log is not evidence of a #203 root cause.
- The issue states that the original failing assertion messages were not captured. No evidence currently distinguishes a test timeout, an assertion race, or another cause. Do not increase timeouts, add retries, or alter assertions without reproducing or obtaining the original failure.
- Next actionable input: the complete stdout/stderr of a failing #203 run, exact source SHA, test name, runtime versions, CPU quota/load conditions, and any unhandled-error stack. Reproduce that failure before editing tests, then rerun the same conditions and the ten-run acceptance check after a focused fix.
- No Issue closure, acceptance checkbox, commit, push, PR creation, merge, or deployment occurred. The original checkout's existing changes were preserved. Human acceptance remains required; evidence belongs with #203 and the owner's current weekly report after authorization to publish.
- Security/privacy/authorization impact: none to application behavior; test-only investigation with synthetic data. Residual risk: the reported intermittent failures remain unexplained and may recur.
