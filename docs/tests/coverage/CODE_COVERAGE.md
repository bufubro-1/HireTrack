# Code coverage and execution evidence

Application source `d4566d300a6f09a7aec7e6b33749ea550c5363f2`. The [requirements matrix](TRACEABILITY_MATRIX.md) counts mapped requirements separately.

## Code coverage measurement

Coverage.py 7.17.5 measured `backend/app` in two offline environments. Line coverage uses executed statements divided by executable statements. Branch coverage uses exercised control-flow exits divided by total branch exits. The statements counted by the tool are specific to each run's Python version. The instrumented runs exclude opt-in MongoDB and Chromium execution. CI supplies a separate real-MongoDB execution record.

### Linux instrumented run

Docker Linux used Python 3.12.16 and the project's hash-locked backend dependencies.

| Measure | Observed | Total | Rate |
|---|---:|---:|---:|
| Executable statements | 3,982 | 4,182 | 95.22% |
| Branch exits | 1,081 | 1,222 | 88.46% |

The [48-module breakdown](coverage-linux-summary.json) was exported after
Pytest returned exit 1 with **1,905 passed, one failed, 42 skipped and five
warnings**. The failing synthetic loopback Gemini transport case expected
three observed requests after a stall. The backoff assertion matched and the
server recorded zero requests. A focused instrumented repeat of
`test_gemini_transport.py::test_a_stalled_provider_fails_the_stage_with_the_timeout_code_after_three_bounded_attempts`
on the same Linux runner, after the concurrent scan ended, passed. The
full-run failure remains in the count. The separate Linux CI run passed the
complete offline suite.

### Windows diagnostic run

The reused Windows environment ran Python 3.14.0.

| Measure | Observed | Total | Rate |
|---|---:|---:|---:|
| Executable statements | 3,940 | 4,146 | 95.03% |
| Branch exits | 1,077 | 1,222 | 88.13% |

The [48-module breakdown](coverage-windows-summary.json) was exported after
Pytest returned exit 1 with **1,862 passed, 21 failed, 65 skipped and six
warnings**. The failures include the POSIX watchdog guard on Windows and
timing/subprocess assertions in the loopback AI transport and MongoDB driver
tests. Optional boto3 and platform/environment-gated cases account for skips.
An uninstrumented repeat of four selected cases produced three passes and one
`ProviderTimeout` in
`test_gemini_transport.py::test_the_adapter_works_end_to_end_over_the_transport`.
The Windows timing issue is unresolved. The focused repeat also exercised the
two resolver-deadline variants and the MongoDB background-monitoring deadline.
The percentages describe execution reached in the diagnostic run. The passing
Linux CI results below provide separate suite evidence.

Fresh local Behave reported 55 scenarios and 204 steps passed, with no failures,
skips or undefined steps. The explicit UC-07 selection passed all five scenarios
and 19 steps. Its other 50 scenarios were excluded by the tag filter.

```powershell
python -m behave tests/bdd/features --format progress --no-snippets
python -m behave tests/bdd/features --tags "@automated and @uc07" --format progress --no-snippets
```

From `backend/` with Coverage.py available and `COVERAGE_FILE` directed to a scratch directory:

```powershell
python -m coverage run --branch --source app -m pytest tests -q -rs --tb=line -p no:cacheprovider
# The Linux diagnostic used -ra in place of -rs.
python -m coverage json -o coverage-backend.json
python -m coverage xml -o coverage-backend.xml
```

Frontend line and branch coverage were unmeasured in this package. Frontend test count and build status are available from the pinned CI run. Python statement and branch measurements do not include frontend, subprocesses without instrumentation, or live-service acceptance.

## Test execution on the same source

| Environment | Command or job | Result |
|---|---|---|
| Linux CI, Python 3.12 | `python -m pytest tests -q -rs` | 1,906 passed, 42 skipped, 5 warnings. Opt-in integration tests were intentionally disabled in this job. |
| Linux CI, Python 3.12 | `python -m behave tests/bdd/features --tags @automated --format progress --no-snippets` | 55 scenarios and 204 steps passed. Zero failed or skipped. |
| Linux CI, standalone MongoDB 7.0 | `python -m pytest tests -q -rs` with `HIRETRACK_TEST_MONGO_URI` pointed to the isolated loopback database | 1,947 passed, 1 skipped, 5 warnings. The skipped test is the opt-in browser journey. |
| Linux CI, Node 22.13.0 and pnpm 11.28.5 | `pnpm test`, `pnpm lint`, `pnpm build` | 187 tests passed across 14 files. Lint and build passed. |
| Linux CI, infrastructure | `python -m pytest infra/aws/tests -q` and pinned actionlint | 38 tests and 89 subtests passed. actionlint passed. |

The completed [GitHub CI run](https://github.com/bufubro-1/HireTrack/actions/runs/45253869979) covers the exact source above. Local execution and hosted staging observations are tracked separately.
