# Code coverage and execution evidence

Instrumented coverage source: [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560) (verified by [CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234)). Submission branch `test_work` CI baseline: [`06bcc09`](https://github.com/bufubro-1/HireTrack/commit/06bcc094bf51f64c8aeaa81b1b07026f1e55c82d) ([CI run 45424488382](https://github.com/bufubro-1/HireTrack/actions/runs/45424488382), adding 9 backend tests and 4 infrastructure tests from `#234`, `#237`, and `#240`). The [requirements matrix](TRACEABILITY_MATRIX.md) tracks per-requirement backend and frontend test mappings separately.

## 1. Backend code coverage measurement (`e701465`)

Coverage.py 7.17.5 measured `backend/app` (49 modules) in an isolated Docker Linux environment matching CI (Python 3.12.16 and the repository's hash-locked `backend/requirements.lock`). Line coverage uses executed statements divided by executable statements; branch coverage uses exercised control-flow exits divided by total branch exits. The offline instrumented run excludes opt-in MongoDB and browser journeys; GitHub CI supplies the separate real-MongoDB execution record on the exact same commit.

### Linux instrumented run (`e701465` — zero failures)

Docker Linux (`python:3.12-slim`), Python 3.12.16, hash-locked backend dependencies, zero concurrent host load.

| Measure | Observed | Total | Rate |
|---|---:|---:|---:|
| Executable statements | 4,111 | 4,309 | **95.40%** |
| Branch exits | 1,133 | 1,274 | **88.93%** |

The [49-module breakdown](coverage-linux-summary.json) was exported after Pytest exited **0** with **1,966 passed, 0 failed, 42 skipped and 5 warnings** (matching the pinned `e701465` CI offline count). This supersedes the earlier `d4566d3` Week 8 review-draft run (`95.22%` / `88.46%`) that recorded one transient loopback-timeout failure during concurrent SonarQube scanning.

```bash
python -m coverage run --branch --source app -m pytest tests -q -rs --tb=line -p no:cacheprovider
python -m coverage json -o coverage-backend.json
```

### Lowest-coverage backend modules and gap analysis

While aggregate backend coverage exceeds 95% statements and 88% branches, the following 8 modules carry the lowest statement or branch coverage in [coverage-linux-summary.json](coverage-linux-summary.json):

| Module | Statements | Stmt % | Branches | Branch % | Primary uncovered paths & risk assessment |
|---|---:|---:|---:|---:|---|
| `app/notification_dispatch.py` | 76 / 98 | **77.55%** | 20 / 32 | **62.50%** | Standalone operator CLI entrypoint (`__main__`, `KeyboardInterrupt`, live `MongoClient` / `boto3` SES wiring, and `inspect`/`reconcile` subprocess wrappers). Core dispatch state-machine and retry rules live in `app/status_notifications.py`. **Action:** add CLI subcommand unit tests with mocked `MongoClient` and `build_ses_client`. |
| `app/prepare_runtime_indexes.py` | 43 / 50 | **86.00%** | 4 / 6 | **66.67%** | Operator index-setup CLI (`__main__`, `KeyboardInterrupt`, connection-refused exits). Underlying index definitions in `app/runtime_indexes.py` are covered at **95.77%** (68/71). |
| `app/recruitment.py` | 218 / 253 | **86.17%** | 36 / 42 | **85.71%** | Defensive `PyMongoError` → `503` catch handlers, startup MongoDB client wiring, and fallback error formatting. Core auth/JWT/bcrypt and requisition paths are covered. |
| `app/workflow_operations.py` | 40 / 46 | **86.96%** | 12 / 18 | **66.67%** | Concurrent optimistic-locking race-loser branches in `commit()` when `find_one_and_update` returns `None` under simultaneous writes. Exercised in real-MongoDB integration tests (`2,016` tests on `06bcc09`) that run outside the offline coverage pass. |
| `app/status_notifications.py` | 221 / 248 | **89.11%** | 72 / 94 | **76.60%** | Defensive reconciliation error branches (`unknown` outcome recovery) and live SES transport error classification paths. |
| `app/audit_materializer.py` | 226 / 251 | **90.04%** | 84 / 106 | **79.25%** | Malformed historical embedded-intent guards and database failure rollbacks during canonical audit materialization. |
| `app/interview_workflow.py` | 182 / 200 | **91.00%** | 38 / 54 | **70.37%** | Legacy two-score scorecard read-only compatibility paths and rare concurrent revision-conflict exits during reopen/submit. |
| `app/candidate_access.py` | 149 / 161 | **92.55%** | 37 / 48 | **77.08%** | Secondary IP-throttle / storage-unavailability defensive branches when candidate self-service is enabled. |

*Note on small helper branch ratios:* `app/ai/schemas.py` (`98.04%` stmts, `75.00%` branches, 3/4) and `app/ai/gemini_prompts.py` (`100.00%` stmts, `75.00%` branches, 12/16) have small branch denominators where 1–4 defensive loop-exit branches remain unexercised.

### Historical Windows diagnostic run (`d4566d3`)

An earlier diagnostic run on Windows (Python 3.14.0, commit `d4566d3`, [48-module breakdown](coverage-windows-summary.json)) measured **95.03% statements (3,940/4,146)** and **88.13% branches (1,077/1,222)** with 1,862 passed, 21 failed (POSIX-only watchdog and Windows loopback timing issues), and 65 skipped. It is preserved as historical platform diagnostics; Linux Python 3.12 is the authoritative runtime and CI target.

---

## 2. Frontend code coverage measurement (`e701465`)

Vitest 3.2.7 with `@vitest/coverage-v8@3.2.7` measured `frontend/src` (27 TypeScript/TSX application modules, excluding `*.test.*`, `*.spec.*`, and `vite-env.d.ts`) inside an isolated `node:22.13.0-bookworm-slim` container (`pnpm 11.28.5`, frozen lockfile, ephemeral scratch coverage package so repository `package.json` and `pnpm-lock.yaml` remained unchanged).

| Measure | Observed | Total | Rate |
|---|---:|---:|---:|
| Statements | 4,012 | 4,187 | **95.82%** |
| Branches | 1,603 | 1,859 | **86.22%** |
| Functions | 229 | 240 | **95.41%** |
| Lines | 4,012 | 4,187 | **95.82%** |

All **14 test files / 187 tests passed (exit 0, 0 failed)**. Per-file metrics are exported in [coverage-frontend-summary.json](coverage-frontend-summary.json).

```bash
pnpm exec vitest run --coverage --coverage.provider=v8 \
  --coverage.reporter=json-summary --coverage.reporter=text \
  --coverage.include="src/**/*.{ts,tsx}" \
  --coverage.exclude="src/**/*.test.{ts,tsx}" \
  --coverage.exclude="src/**/*.spec.{ts,tsx}" \
  --coverage.exclude="src/vite-env.d.ts"
```

### Lowest-coverage frontend modules and gap analysis

Examining per-module metrics in [coverage-frontend-summary.json](coverage-frontend-summary.json) highlights where UI and API-client branch coverage is weakest:

| Module | Statements | Stmt % | Branches | Branch % | Functions | Primary uncovered paths & risk assessment |
|---|---:|---:|---:|---:|---:|---|
| `src/main.tsx` | 0 / 6 | **0.00%** | 0 / 1 | **0.00%** | 0 / 1 (0.00%) | 6-line React `createRoot` DOM mount bootstrap. Exercised in browser smoke/staging runs rather than JSDOM unit tests. |
| `src/jobs.ts` | 41 / 51 | **80.39%** | 36 / 42 | **85.71%** | 5 / 5 (100%) | Multi-page `while (cursor)` pagination loop and repeated-cursor cycle guard in `listJobs()` (currently unit-tested with single-page public job lists; multi-page cursor testing exists for staff requisitions in `LiveRequisitions.test.tsx`). **Action:** add multi-page public job cursor test. |
| `src/LiveUsers.tsx` | 276 / 295 | **93.55%** | 79 / 102 | **77.45%** | 12 / 12 (100%) | **Lowest non-bootstrap branch coverage.** Uncovered branches are secondary bilingual error-fallback and disabled-state UI paths during administrator account creation and role updates. |
| `src/users.ts` | 77 / 82 | **93.90%** | 43 / 53 | **81.13%** | 10 / 10 (100%) | Defensive non-JSON / network-abort error normalization branches in admin API client calls. |
| `src/Interviews.tsx` | 639 / 679 | **94.10%** | 211 / 242 | **87.19%** | 24 / 27 (88.88%) | Large interviewer workspace (679 lines); uncovered code is primarily legacy read-only scorecard fallback UI and edge cancellation handlers. |
| `src/LiveRequisitions.tsx` | 206 / 218 | **94.49%** | 78 / 90 | **86.66%** | 10 / 10 (100%) | Secondary form-validation reset and abort error branches. |
| `src/LiveApplications.tsx` | 1,232 / 1,292 | **95.35%** | 305 / 372 | **81.98%** | 39 / 39 (100%) | Largest frontend file (372 branches, 67 uncovered); combines filters, AI assessment views, transitions, scorecards, and audit/notification panels. Uncovered branches are mostly defensive optional-field renders and bilingual fallback copy. |
| `src/CandidateStatus.tsx` | 185 / 185 | **100.00%** | 86 / 105 | **81.90%** | 15 / 17 (88.23%) | All statements execute, but 19 error/timeout/resend-edge branches and 2 minor UI callbacks remain uncovered. |

*Small helper notes:* `src/demo-applications.ts` has `66.66%` branch coverage (`2/3` branches, `100%` statements) and `src/candidate-status-copy.ts` has `50.00%` function coverage (`1/2` functions, `100%` statements) due to a single localized fallback helper.

---

## 3. Pinned CI test execution across baselines

Because CI evolved between the coverage snapshot (`e701465`), the `test_work` code baseline (`06bcc09`), and subsequent `main` (`703836c`, which merged PR `#247`), exact counts for each commit are reconciled below so all documents report consistent numbers:

| Commit / CI run | Backend offline (`pytest`) | Backend BDD (`behave`) | Real MongoDB 7.0 (`pytest`) | Frontend (`vitest`, lint, build) | Infrastructure (`pytest` + `actionlint`) |
|---|---|---|---|---|---|
| **`e701465`** ([CI 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234)) — *Coverage & SonarQube baseline* | **1,966 passed**, 0 failed, 42 skipped | **10 features / 55 scenarios / 204 steps** passed | **2,007 passed**, 0 failed, 1 skipped | **187 passed** (14 files) | **38 tests + 89 subtests**, `actionlint` passed |
| **`06bcc09`** ([CI 45424488382](https://github.com/bufubro-1/HireTrack/actions/runs/45424488382)) — *`test_work` code baseline (after `#234`, `#237`, `#240`)* | **1,975 passed**, 0 failed, 42 skipped | **10 features / 55 scenarios / 204 steps** passed | **2,016 passed**, 0 failed, 1 skipped | **187 passed** (14 files) | **42 tests + 89 subtests**, `actionlint` passed |
| **`703836c`** ([CI 45593482578](https://github.com/bufubro-1/HireTrack/actions/runs/45593482578)) — *Subsequent `main` after PR `#247` (SES recipient fix)* | **2,063 passed**, 0 failed, 43 skipped | **10 features / 55 scenarios / 204 steps** passed | **2,105 passed**, 0 failed, 1 skipped | **204 passed** (14 files) | **42 tests + 90 subtests**, `actionlint` passed |

*Why the infrastructure count changed from 38 to 42:* Between `e701465` and `06bcc09`, PR `#237` added `infra/aws/tests/test_systemd_boot_unit.py` and PR `#240` added `infra/aws/tests/test_compose_ses_wiring.py` (+4 top-level tests -> **42 tests + 89 subtests**). PR `#247` on `main` (`703836c`) added 1 subtest for the SES sandbox recipient-ARN policy (**42 tests + 90 subtests**).

## 4. Scope boundaries

Coverage metrics quantify offline automated statement, branch, function, and line execution against synthetic fixtures on `e701465`. Between `e701465` and `06bcc09`, only `backend/app/config.py` changed in application source (+21 lines, covered by 9 new tests in `test_config_ses_env.py` and `test_live_smoke.py`). Offline coverage does not instrument subprocesses, live AWS S3/SES transport, real external Gemini model behavior, or independent hosted cloud acceptance (tracked separately under [#106](https://github.com/bufubro-1/HireTrack/issues/106) and [#99](https://github.com/bufubro-1/HireTrack/issues/99)).
