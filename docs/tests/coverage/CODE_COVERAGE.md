# Code coverage and execution evidence

Application source [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560). The [requirements matrix](TRACEABILITY_MATRIX.md) counts mapped requirements separately.

## Backend code coverage measurement

Coverage.py 7.17.5 measured `backend/app` (49 modules) in an isolated Docker Linux environment matching CI (Python 3.12.16 and the repository's hash-locked `backend/requirements.lock`). Line coverage uses executed statements divided by executable statements; branch coverage uses exercised control-flow exits divided by total branch exits. The offline instrumented run excludes opt-in MongoDB and browser journeys; GitHub CI supplies the separate real-MongoDB execution record on the exact same commit.

### Linux instrumented run (`e701465` — zero failures)

Docker Linux (`python:3.12-slim`), Python 3.12.16, hash-locked backend dependencies, zero concurrent host load.

| Measure | Observed | Total | Rate |
|---|---:|---:|---:|
| Executable statements | 4,111 | 4,309 | **95.40%** |
| Branch exits | 1,133 | 1,274 | **88.93%** |

The [49-module breakdown](coverage-linux-summary.json) was exported after Pytest exited **0** with **1,966 passed, 0 failed, 42 skipped and 5 warnings** (matching the pinned CI offline count). This supersedes the earlier `d4566d3` Week 8 review-draft run (`95.22%` / `88.46%`) that recorded one transient loopback-timeout failure during concurrent SonarQube scanning.

```bash
python -m coverage run --branch --source app -m pytest tests -q -rs --tb=line -p no:cacheprovider
python -m coverage json -o coverage-backend.json
```

### Historical Windows diagnostic run (`d4566d3`)

An earlier diagnostic run on Windows (Python 3.14.0, commit `d4566d3`, [48-module breakdown](coverage-windows-summary.json)) measured **95.03% statements (3,940/4,146)** and **88.13% branches (1,077/1,222)** with 1,862 passed, 21 failed (POSIX-only watchdog and Windows loopback timing issues), and 65 skipped. It is preserved as historical platform diagnostics; Linux Python 3.12 is the authoritative runtime and CI target.

---

## Frontend code coverage measurement (`e701465`)

Vitest 3.2.7 with `@vitest/coverage-v8@3.2.7` measured `frontend/src` (27 TypeScript/TSX application modules, excluding `*.test.*`, `*.spec.*`, and `vite-env.d.ts`) inside an isolated `node:22.13.0-bookworm-slim` container (`pnpm 11.28.5`, frozen lockfile, ephemeral scratch coverage package so repository `package.json` and `pnpm-lock.yaml` remained unchanged).

| Measure | Observed | Total | Rate |
|---|---:|---:|---:|
| Statements | 4,012 | 4,187 | **95.82%** |
| Branches | 1,603 | 1,859 | **86.22%** |
| Functions | 229 | 240 | **95.41%** |
| Lines | 4,012 | 4,187 | **95.82%** |

All **14 test files / 187 tests passed (exit 0, 0 failed)**. The only unexecuted module is the 6-line DOM mount entry point (`src/main.tsx`). Per-file metrics are exported in [coverage-frontend-summary.json](coverage-frontend-summary.json).

```bash
pnpm exec vitest run --coverage --coverage.provider=v8 \
  --coverage.reporter=json-summary --coverage.reporter=text \
  --coverage.include="src/**/*.{ts,tsx}" \
  --coverage.exclude="src/**/*.test.{ts,tsx}" \
  --coverage.exclude="src/**/*.spec.{ts,tsx}" \
  --coverage.exclude="src/vite-env.d.ts"
```

---

## Test execution on the exact pinned source (`e701465`)

| Environment | Command or job | Result |
|---|---|---|
| Linux CI, Python 3.12 | `python -m pytest tests -q -rs` | **1,966 passed, 0 failed**, 42 skipped, 5 warnings (opt-in MongoDB/browser disabled in this job). |
| Linux CI, Python 3.12 | `python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | **10 features, 55 scenarios, 204 steps passed**, 0 failed, 0 skipped. |
| Linux CI, standalone MongoDB 7.0 | `python -m pytest tests -q -rs` with `HIRETRACK_TEST_MONGO_URI` | **2,007 passed, 0 failed**, 1 skipped (opt-in browser journey), 5 warnings. |
| Linux CI, Node 22.13.0 and pnpm 11.28.5 | `pnpm test`, `pnpm lint`, `pnpm build` | **187 tests passed** across 14 files. Lint and production build passed. |
| Linux CI, infrastructure | `python -m pytest infra/aws/tests -q` and pinned `actionlint` | **38 tests and 89 subtests passed**. `actionlint` passed. |

The completed [GitHub CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234) verifies all four jobs on commit `e701465d33033f7564b899fa29692e8617a60560`.

## Scope boundaries

Coverage metrics quantify offline automated statement, branch, function, and line execution against synthetic fixtures. They do not measure subprocesses without instrumentation, live AWS S3/SES transport, real external Gemini model behavior, or independent hosted cloud acceptance (tracked separately under [#106](https://github.com/bufubro-1/HireTrack/issues/106) and [#99](https://github.com/bufubro-1/HireTrack/issues/99)).
