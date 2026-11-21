# HireTrack — CI and Quality Control Plan

**Owner:** Emirhan Sandal · **Date:** 14 October 2026
**Status:** CI workflow added on 16 October; OIDC/deploy identity and staging deployment are in subsequent implementation steps.

> **6 November 2026 — AWS-DOC-01:** The GCP/Artifact Registry/Cloud Run and
> Firebase delivery steps below represent the historical plan. The current target
> is AWS, with specific service selections open. The [AWS transition record](../../architecture/AWS_TRANSITION.md)
> defines the future OIDC/IAM, same-commit API/frontend evidence, connected
> health, and rollback gates. The existing staging workflow remains manual and
> GCP-specific; this documentation update does not alter CI, security controls,
> or deployments.

Sources: [Personnel plan](../../PERSONEL_PLAN.md),
[requirements NFR-05–NFR-09](../../REQUIREMENTS.md),
[QA closure](../closure/WEEK_01_CLOSURE_REPORT.md), and
[frontend commands](../../../frontend/README.md).

## CI triggers and boundaries

Checks run on PRs targeting `main` and pushes to `main`, with manual workflow
dispatch enabled for diagnostics. Feature branch contributions are reviewed via
PRs. In PR jobs, `contents: read` is sufficient; no cloud secrets or deployment
permissions are granted. Untrusted PR code is never executed under a privileged
`pull_request_target` trigger. Deployment occurs only after a reviewed `main`
revision and environment approval; `id-token: write` is granted solely to the
federated deployment job.

## Checks and commands

| Check | Working directory / command | Outcome and evidence |
|---|---|---|
| Backend dependencies | `backend`: `python -m pip install -r requirements.txt` | Isolated environment; dependency resolution logged |
| Backend foundation tests | `backend`: `python -m pytest tests/test_health.py -q` | Failure blocks merge |
| Backend acceptance tests | `backend`: `python -m pytest tests/requirements -q` | Separate report; unimplemented behaviors remain visible |
| Frontend dependencies | `frontend`: `pnpm install --frozen-lockfile` | Lockfile drift is not hidden |
| Frontend test | `frontend`: `pnpm test` | Failure blocks merge |
| Frontend lint | `frontend`: `pnpm lint` | Failure blocks merge |
| Frontend build | `frontend`: `pnpm build` | TypeScript/build failure blocks merge |
| Docs and API | Repo: relative links, PlantUML/Mermaid, and OpenAPI validator | Tool version and output attached to artifacts |
| Secret scanning | Selected scanner for PR diffs and history | Finding review; confirmed secret leak blocks merge |

The initial baseline recommendation is Python 3.12 and Node 22.12+; the Python
version is verified by tests. The pnpm version is pinned with the frontend owner
so CI and local runs use the same version. Backend requirement ranges in
`requirements.txt` are not a full lockfile; reproducible dependency pinning is
tracked as a separate item with Efe.

## Initial failing acceptance tests

The backend initially serves `/v1` and `/v1/health`; job, auth, and other
contract endpoints are not yet implemented at this baseline. `tests/requirements`
is a TDD starter suite. Failures in this suite remain visible as a separate
job/artifact; they are never recorded as `PASS` and do not count as feature
completion evidence.

QA owner Umut maps each acceptance test's requirement and current failure cause
to the baseline report. During the transition period, this job is informational;
once a feature is completed, its corresponding acceptance test is promoted to a
required gate. Unexpected regressions are not grouped with known unimplemented
endpoints. Behave feature files were not yet present at initial drafting; no BDD
execution is claimed here.

## Subsequent quality gates

- SonarCloud: configure project access, analysis scope, and coverage artifacts.
  Dependencies required for coverage generation are not assumed to be pre-installed;
  thresholds are decided with Efe and Umut. The current specification does not
  mandate a fixed percentage.
- k6: measure synthetic job posting and application flows on staging. Umut and
  Emirhan approve user load, duration, error rate, and p95 thresholds under
  R-05. Measuring the health endpoint alone is not performance evidence for ATS
  user journeys.
- Security: under NFR-02–NFR-05, test 401/403/422 responses, role separation,
  CORS, upload verification, and log redaction as the corresponding features are
  implemented.

## Staging deployment and rollback

Backend: passing checks → image build → Artifact Registry → Cloud Run revision →
`/v1/health` JSON verification. HTTP 200 alone is insufficient; staging DB
acceptance requires `ok/connected`.

Frontend: build from the same commit → Firebase staging/preview → SPA route and
API connectivity checks. The [Firebase PR preview](https://firebase.google.com/docs/hosting/github-integration)
option is evaluated against access and trust boundaries. Mock demo evidence and
live integration evidence are recorded separately.

If verification fails, the release is not declared successful. The previous
backend revision and frontend release are recorded for rollback. If a data
migration is involved, backward compatibility is evaluated with Efe.

For every run, the commit SHA, job outcome, test summary, tool versions, open
findings, and artifact links are retained and linked to the Project once access
is available.

## Verification record for this plan

On 14 October 2026, commands were verified against the existing `package.json`,
backend test paths, and README.

| Check | Result | Evidence / follow-up |
|---|---|---|
| Frontend dependencies | PASS | `pnpm install --frozen-lockfile` completed without modifying the lockfile. |
| Frontend test | PASS | `pnpm test`: 5 test files, 24 tests passed. |
| Frontend lint and build | PASS | `pnpm lint` and `pnpm build` succeeded. |
| OpenAPI | PASS, 2 warnings | Redocly validated the contract; `info.license` and `/health` 4XX response warnings are tracked consistently with QA OBS-01. |
| Backend dependencies | PASS | `requirements.txt` resolved in a temporary Python 3.14 environment. |
| Backend health tests | BLOCKED | Discovery in `tests/test_health.py` found two tests, but each timed out after 10 seconds during the `TestClient` call. Not reported as passing; Efe will review version ranges/compatibility. |
| Backend acceptance tests | NOT RUN | Not executed prior to resolving the health test hang; unimplemented endpoints remain informational acceptance tests. |
| PlantUML render | NOT RUN | CLI not found; render evidence must be generated prior to review. |

No workflow, SonarCloud, k6, or live deployment is reported as passing at that
initial step.

### 16 October GitHub Actions baseline

[`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) defines two
required jobs on PRs targeting `main`, pushes to `main`, and manual runs:
backend health tests on Python 3.12, and frontend test, lint, and build on
Node 22.13. The workflow is restricted to `contents: read` and includes no
secrets, deployment permissions, or `id-token: write`.
[PR #18 CI run](https://github.com/bufubro-1/HireTrack/actions/runs/38887695199)
completed both the backend health and frontend test/lint/build jobs
successfully.

### 16 October container-based re-verification

In a Python 3.12 image built from `backend/Dockerfile`,
`PYTHONPATH=/app pytest -p no:cacheprovider -q tests/test_health.py` executed
and resulted in **2 tests PASS** (0.39s). A deprecation warning was emitted by
the FastAPI/TestClient dependency without affecting test success. This result
indicates that the 14 October timeout in the Python 3.14 environment was likely
due to Python version/environment compatibility rather than application logic.
Backend acceptance tests, BDD scenarios, CD workflows, and staging acceptance
remain open.
