# Non-functional test results

Tested repository revision `d4566d300a6f09a7aec7e6b33749ea550c5363f2`. PM-led staging used the separately pinned deployment below. See [#76](https://github.com/bufubro-1/HireTrack/issues/76) and [#103](https://github.com/bufubro-1/HireTrack/issues/103).

| Area | Executed check and result | Interpretation |
|---|---|---|
| Authentication and authorization | The [pinned CI run](https://github.com/bufubro-1/HireTrack/actions/runs/45253869979) passed the [JWT/password checks](../../../backend/tests/requirements/test_nfr03_authentication.py), [scoped audit reads](../../../backend/tests/test_audit_read.py), [workflow role and state checks](../../../backend/tests/requirements/test_uc04_pipeline.py) and [scorecard revocation checks](../../../backend/tests/requirements/test_uc05_scorecards.py). | Synthetic automated security regressions cover API enforcement. The assigned security/penetration evidence and live negative mutation checks remain open. |
| Privacy and secret hygiene | CI passed [current-tree secret hygiene](../../../infra/aws/tests/test_secret_hygiene.py), [sanitized provider audit](../../../backend/tests/ai/test_provider_and_audit.py) and [notification privacy](../../../backend/tests/requirements/test_uc08_notifications.py). | Evidence covers tracked content and exercised output boundaries. Historical repository exposure and live environment logs are outside this result. |
| Processing resilience | The standalone MongoDB job passed 1,947 tests with one opt-in browser skip. Relevant checks include [worker claim/publication](../../../backend/tests/test_local_mongodb_worker.py), [watchdog process recovery](../../../backend/tests/test_local_mongodb_watchdog.py) and [processing failure preservation](../../../backend/tests/requirements/test_nfr06_processing_resilience.py). | The real database evidence covers isolated MongoDB. Production-like storage/provider failures and coordinated cloud rollback remain open under [#106](https://github.com/bufubro-1/HireTrack/issues/106) and [#104](https://github.com/bufubro-1/HireTrack/issues/104). |
| TLS and anonymous access | The 23 November [PM-led staging session](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7113749343) recorded 12 passing HTTPS GET smoke checks on source `9813023770e6bcc00445dfa365c38c44e26170d2`, with eight anonymous protected-route denials and valid certificate verification. | This is observed behavior on a version-pinned base release. A separate 22 November check found an audit-read route contract mismatch. [PR #224](https://github.com/bufubro-1/HireTrack/pull/224) merged the scoped route implementation. Deployed re-verification is pending. |
| Deployment and configuration | The same CI run passed 38 infrastructure tests, 89 subtests and actionlint. The [operator stop record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7113857473) records the staging host verified stopped at 23:59:52 Europe/Istanbul on 23 November. | The deployment workflow tests and operator shutdown record have distinct scopes. Cloud restore/rollback and automated OIDC deployment acceptance remain open. |
| Code quality | See [SonarQube results and mitigation](../quality/SONARQUBE.md). | Static analysis is one source of quality evidence. Runtime test results and security review are documented separately. |

## Performance

The committed [k6 workload](../../../deploy/k6/metadata.k6.js) targets the public health, jobs list and job detail endpoints at 10 virtual users for five minutes, with total and per-route p95 at or below 1,000 ms and a zero failed-request threshold. The hosted run needs the approved staging window and a published synthetic job. The staging host was stopped after the 23 November test window. Hosted k6 and separate AI timing are **NOT RUN** in the available [#103 handoff](https://github.com/bufubro-1/HireTrack/issues/103#issuecomment-7063385369).

### Local workload result

Grafana k6 v2.4.0 ran the committed script at 10 virtual users for five minutes
against the real FastAPI routes served by Uvicorn on Windows loopback. The
database adapter was in-process mongomock with one published synthetic job. Every
endpoint returned 200 in the preflight and every scripted check passed.

| Local metric | Observed |
|---|---:|
| HTTP requests | 8,463 |
| Failed requests | 0 |
| Overall HTTP p95 | 44.8 ms |
| Health p95 | 45.7 ms |
| Jobs list p95 | 42.8 ms |
| Job detail p95 | 45.1 ms |

All scripted thresholds passed with exit 0. This validates the workload and the
loopback route timing. Hosted TLS, network, Atlas and provider latency are outside
this measurement. [Selected k6 result metrics](k6-loopback-summary.json).

```powershell
k6 run --quiet --summary-export k6-summary.json -e STAGING_ORIGIN=http://127.0.0.1:<port> -e SYNTHETIC_JOB_ID=<fixture-id> deploy/k6/metadata.k6.js
```

## Assigned security assessment

The automated authorization, input-validation and data-minimization checks above are executed regression evidence. The broader [#103 security and penetration assessment](https://github.com/bufubro-1/HireTrack/issues/103) has no published result at this checkpoint. Its owner is Emirhan. The report retains this item as **PENDING**.
