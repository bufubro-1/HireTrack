# Non-functional test results

Application source [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560). See the [course report](../../CMPE331/SOFTWARE_TESTING_REPORT.md) for interpretation and [Security Testing and Penetration Assessment](SECURITY_AND_PENTEST.md) for the full OWASP API Top 10 and OWASP ZAP 2.17.0 analysis.

## Non-functional evidence summary

| Area | Executed evidence | Limitation or open disposition |
|---|---|---|
| Authentication and authorization (NFR-03, NFR-04) | [Pinned CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234) passed [OWASP API Top 10 negative checks](../../../backend/tests/requirements/test_security_owasp_api.py), [JWT/password & runtime dummy-bcrypt checks](../../../backend/tests/test_recruitment_read.py), [NFR-03 auth](../../../backend/tests/requirements/test_nfr03_authentication.py), [scoped audit reads](../../../backend/tests/test_audit_read.py), [workflow RBAC](../../../backend/tests/requirements/test_uc04_pipeline.py), and [scorecard revocation](../../../backend/tests/requirements/test_uc05_scorecards.py). | Automated API enforcement verified locally and in CI. Live negative mutation checks on hosted staging remain under [#106](https://github.com/bufubro-1/HireTrack/issues/106). |
| Penetration testing (OWASP ZAP 2.17.0) | [Security & Pentest Assessment](SECURITY_AND_PENTEST.md) and [zap-local-summary.json](zap-local-summary.json): active OpenAPI scan passed **118 rules** with **0 High / 0 Medium** alerts; baseline SPA scan passed **58 rules** and identified concrete staging edge-header hardening items (`CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Permissions-Policy`). | Executed against isolated local Docker stack (`FastAPI + MongoDB 7.0 + built SPA`). Active scanning against AWS Free Tier host is excluded without operator/AWS scope. |
| Privacy and secret hygiene (NFR-05) | CI passed [current-tree secret hygiene](../../../infra/aws/tests/test_secret_hygiene.py), [sanitized provider audit](../../../backend/tests/ai/test_provider_and_audit.py), and [notification privacy](../../../backend/tests/requirements/test_uc08_notifications.py). | Covers tracked content and exercised output boundaries. Historical repository exposure and live environment logs are documented separately (`SECURITY.md`). |
| Processing resilience (NFR-06) | Standalone MongoDB 7.0 CI job passed **2,007 tests** (1 opt-in browser skip), including [worker claim/publication](../../../backend/tests/test_local_mongodb_worker.py), [watchdog recovery](../../../backend/tests/test_local_mongodb_watchdog.py), and [failure preservation](../../../backend/tests/requirements/test_nfr06_processing_resilience.py). | Real database evidence covers isolated MongoDB 7.0. Hosted cloud fault/rollback rehearsal remains open under [#106](https://github.com/bufubro-1/HireTrack/issues/106) and [#104](https://github.com/bufubro-1/HireTrack/issues/104). |
| TLS and anonymous access | The 23 November [PM-led staging session](https://github.com/bufubro-1/HireTrack/issues/106#issuecomment-7113749343) recorded 12 passing HTTPS GET smoke checks on source `9813023770e6bcc00445dfa365c38c44e26170d2`, valid `Let's Encrypt YE1` certificate verification, HTTP→HTTPS `301`, and anonymous protected-route denials (`401`). | Observed on pinned base release `9813023`. Redeployment and live verification of newer merged routes (`#224`, `#217`, `#235`) remain pending under [#106](https://github.com/bufubro-1/HireTrack/issues/106). |
| Deployment and configuration | CI passed **38 infrastructure tests, 89 subtests**, and pinned `actionlint`. Operator [stop record](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7113857473) verified EC2 stopped on 23 November. | Automated OIDC deploy remains blocked by AWS Free Plan IAM OIDC restriction (recorded 21 Nov PM decision on [#102](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-7063720302)). |
| Code quality (SonarQube) | See [SonarQube analysis and mitigation](../quality/SONARQUBE.md) — `python:S6437` BLOCKER fixed in [#235](https://github.com/bufubro-1/HireTrack/pull/235) and re-scanned on `e701465`. | Static analysis complements runtime coverage and security assessments. |

## Performance (NFR-08)

The committed [k6 workload](../../../deploy/k6/metadata.k6.js) targets `/v1/health`, `/v1/jobs?limit=20`, and `/v1/jobs/{id}` at **10 virtual users for 5 minutes**, requiring overall and per-route `p(95) <= 1,000 ms`, `http_req_failed rate == 0`, and `checks rate == 1`.

### 1. Real MongoDB 7.0 + FastAPI container benchmark (`e701465` — 24 November 2026)

Grafana k6 **v2.4.0** (`grafana/k6@sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e`) executed the unmodified `deploy/k6/metadata.k6.js` script against the actual containerized FastAPI/Uvicorn application (`e701465`) backed by a real **MongoDB 7.0** container (real TCP/BSON database queries, one synthetic published job). All thresholds passed.

| Metric (Real MongoDB 7.0 + FastAPI) | Observed | Threshold |
|---|---:|---|
| HTTP requests | **8,946** (29.72 req/s, 2,982 iterations) | — |
| Failed requests | **0** (`0.00%`) | `rate == 0` (PASS) |
| Scripted checks (`200 OK`) | **8,946 / 8,946** (`100.00%`) | `rate == 1` (PASS) |
| Overall HTTP p95 / p99 / max | **4.15 ms** / 5.77 ms / 27.97 ms | `p(95) <= 1,000 ms` (PASS) |
| `/v1/health` p95 / avg | **4.25 ms** / 2.34 ms | `p(95) <= 1,000 ms` (PASS) |
| `/v1/jobs?limit=20` p95 / avg | **4.15 ms** / 2.40 ms | `p(95) <= 1,000 ms` (PASS) |
| `/v1/jobs/{id}` p95 / avg | **3.99 ms** / 2.04 ms | `p(95) <= 1,000 ms` (PASS) |

Exported metrics: [k6-local-mongodb-summary.json](k6-local-mongodb-summary.json).

```bash
docker run --rm --network host \
  -v "$PWD/deploy/k6:/scripts:ro" \
  grafana/k6:latest run \
  -e STAGING_ORIGIN="http://127.0.0.1:18080" \
  -e SYNTHETIC_JOB_ID="<synthetic-24-hex-job-id>" \
  /scripts/metadata.k6.js
```

### 2. Earlier loopback dry run (`d4566d3` — mongomock baseline)

The earlier Windows loopback dry run against in-process `mongomock` ([k6-loopback-summary.json](k6-loopback-summary.json)) recorded **8,463 requests**, **0 failures**, and **44.8 ms overall p95** (`health`: 45.7 ms, `jobs`: 42.8 ms, `job`: 45.1 ms).

### 3. Hosted EC2 staging k6 status

Hosted HTTPS k6 against `https://13.51.244.223` (measuring internet TLS, Caddy proxy, and MongoDB Atlas latency) and separate live AI latency measurement remain **NOT RUN** pending an authorized EC2 staging window coordinated with `@Emoli22` under [#103](https://github.com/bufubro-1/HireTrack/issues/103) and [#144](https://github.com/bufubro-1/HireTrack/issues/144) (EC2 host verified stopped after the 23 November QA window).
