# Non-functional test results

Application code baseline [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560) / hosted staging release [`bb4903b`](https://github.com/bufubro-1/HireTrack/commit/bb4903b5a2fd5de74061882de08a9817f79c23d8) (`main` CI [45412282239](https://github.com/bufubro-1/HireTrack/actions/runs/45412282239), [45424488382](https://github.com/bufubro-1/HireTrack/actions/runs/45424488382) on `06bcc09`). See the [course report](../../CMPE331/SOFTWARE_TESTING_REPORT.md) for interpretation and [Security Testing and Penetration Assessment](SECURITY_AND_PENTEST.md) for the full OWASP API Top 10 and OWASP ZAP 2.17.0 analysis.

## Non-functional evidence summary

| Area | Executed evidence | Limitation or open disposition |
|---|---|---|
| **Performance — Hosted AWS EC2 staging (NFR-08)** | Grafana k6 `v2.4.0` (`deploy/k6/metadata.k6.js`, 10 VUs, 5 min) against **`https://13.51.244.223`** (`bb4903b`, Caddy HTTPS + MongoDB Atlas): **7,035 requests, 0 failures (`0.00%`), 100% checks, 95.65 ms overall p95** (`<= 1,000 ms` target). [k6-hosted-staging-summary.json](k6-hosted-staging-summary.json). | Covers public metadata endpoints under HTTPS + Atlas. Separate live AI provider latency remains gated under [#99](https://github.com/bufubro-1/HireTrack/issues/99). |
| **Authentication and authorization (NFR-03, NFR-04)** | [Pinned CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234) passed [OWASP API Top 10 negative checks](../../../backend/tests/requirements/test_security_owasp_api.py), [JWT/password & runtime dummy-bcrypt checks](../../../backend/tests/test_recruitment_read.py), [NFR-03 auth](../../../backend/tests/requirements/test_nfr03_authentication.py), [scoped audit reads](../../../backend/tests/test_audit_read.py), [workflow RBAC](../../../backend/tests/requirements/test_uc04_pipeline.py), and [scorecard revocation](../../../backend/tests/requirements/test_uc05_scorecards.py). | Automated API enforcement verified locally, in CI, and via 24 Nov live staging revocation/role-mutation/anonymous-denial checks. |
| **Penetration testing (OWASP ZAP 2.17.0)** | [Security & Pentest Assessment](SECURITY_AND_PENTEST.md) and [zap-local-summary.json](zap-local-summary.json): active OpenAPI scan passed **118 rules** with **0 High / 0 Medium** alerts; baseline SPA scan passed **58 rules** and identified concrete staging edge-header hardening items (`CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Permissions-Policy`). | Executed against isolated local Docker stack (`FastAPI + MongoDB 7.0 + built SPA`). Active/destructive scanning against AWS Free Tier host is excluded. |
| **TLS, headers, and anonymous access (24 Nov live)** | Live check against `https://13.51.244.223` (`bb4903b`) confirmed valid `Let's Encrypt YE1` TLS (`notAfter=Nov 29 08:52:48 2026 GMT`), HTTP→HTTPS `301`, `HTTP/2 200` with `Server` header stripped (`header -Server`), and **8/8 anonymous protected routes returning `401`** — including `/v1/applications/.../audit-records` → **`401`** (live proof that the 22 Nov `404` contract gap is closed). | Live SES sandbox verification caught a real IAM `Resource` policy restriction (recipient identity ARN missing in `notification-sender.yml`), tracked for a follow-up PR (`#172` / `#144`). |
| **Privacy and secret hygiene (NFR-05)** | CI passed [current-tree secret hygiene](../../../infra/aws/tests/test_secret_hygiene.py), [sanitized provider audit](../../../backend/tests/ai/test_provider_and_audit.py), and [notification privacy](../../../backend/tests/requirements/test_uc08_notifications.py). | Covers tracked content and exercised output boundaries. Historical exposure and live log rules are documented in `SECURITY.md`. |
| **Processing resilience (NFR-06)** | Standalone MongoDB 7.0 CI job passed **2,007 tests** (1 opt-in browser skip), including [worker claim/publication](../../../backend/tests/test_local_mongodb_worker.py), [watchdog recovery](../../../backend/tests/test_local_mongodb_watchdog.py), and [failure preservation](../../../backend/tests/requirements/test_nfr06_processing_resilience.py). | Real database evidence covers isolated MongoDB 7.0. Live worker enablement (`#142`) and full rollback rehearsal (`#104`) remain tracked separately. |
| **Deployment and configuration (NFR-09)** | CI passed **42 infrastructure tests + 89 subtests** (`06bcc09`) and pinned `actionlint`. | Automated OIDC deploy remains restricted by AWS Free Plan IAM OIDC limits (21 Nov PM decision on [#102](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-7063720302)). |
| **Code quality (SonarQube)** | See [SonarQube analysis and mitigation](../quality/SONARQUBE.md) — `python:S6437` BLOCKER fixed in [#235](https://github.com/bufubro-1/HireTrack/pull/235) and re-scanned on `e701465` (**0 bugs, 0 vulnerabilities, `security_rating: A`**). | Static analysis complements runtime coverage and security assessments. |

---

## Performance (NFR-08)

The committed [k6 workload](../../../deploy/k6/metadata.k6.js) targets `/v1/health`, `/v1/jobs?limit=20`, and `/v1/jobs/{id}` at **10 virtual users for 5 minutes**, requiring overall and per-route `p(95) <= 1,000 ms`, `http_req_failed rate == 0`, and `checks rate == 1`.

### 1. Hosted AWS EC2 staging benchmark (`https://13.51.244.223`, release `bb4903b` — 24 November 2026)

Grafana k6 **v2.4.0** (`grafana/k6@sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e`) ran the unmodified `deploy/k6/metadata.k6.js` script over the public internet against **hosted AWS EC2 (`eu-north-1`) + Caddy Let's Encrypt HTTPS + nginx + FastAPI + MongoDB Atlas** inside the authorized 24 November staging window ([#144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135646322)). **All thresholds passed (`exit 0`).**

| Metric (Hosted AWS EC2 + Caddy HTTPS + MongoDB Atlas) | Observed | Threshold |
|---|---:|---|
| HTTP requests | **7,035** (23.36 req/s, 2,345 complete iterations) | — |
| Failed requests | **0** (`0.00%`) | `rate == 0` (**PASS**) |
| Scripted checks (`200 OK`) | **7,035 / 7,035** (`100.00%`) | `rate == 1` (**PASS**) |
| **Overall HTTP p95** (avg / p99 / max) | **95.65 ms** (93.65 ms / 101.24 ms / 398.31 ms) | `p(95) <= 1,000 ms` (**PASS**) |
| `/v1/health` p95 / avg / max | **95.06 ms** / 93.32 ms / 398.31 ms | `p(95) <= 1,000 ms` (**PASS**) |
| `/v1/jobs?limit=20` p95 / avg / max | **95.81 ms** / 93.95 ms / 288.58 ms | `p(95) <= 1,000 ms` (**PASS**) |
| `/v1/jobs/{id}` p95 / avg / max | **95.72 ms** / 93.68 ms / 266.55 ms | `p(95) <= 1,000 ms` (**PASS**) |

Exported metrics: [k6-hosted-staging-summary.json](k6-hosted-staging-summary.json).

```bash
docker run --rm \
  -v "$PWD/deploy/k6:/scripts:ro" \
  grafana/k6:latest run --summary-export k6-hosted-staging-raw.json \
  -e STAGING_ORIGIN="https://13.51.244.223" \
  -e SYNTHETIC_JOB_ID="6b033242839d91a2d4e9fcb3" \
  /scripts/metadata.k6.js
```

### 2. Local real MongoDB 7.0 + FastAPI container benchmark (`e701465` — 24 November 2026)

Running the same script against containerized FastAPI + real local **MongoDB 7.0** (isolating backend + database latency without internet RTT) recorded **8,946 requests**, **0 failures (`0.00%`)**, and **4.15 ms overall p95** (`health`: 4.25 ms, `jobs`: 4.15 ms, `job`: 3.99 ms). Exported metrics: [k6-local-mongodb-summary.json](k6-local-mongodb-summary.json).

### 3. Earlier loopback dry run (`d4566d3` — mongomock baseline)

The earlier Windows loopback dry run against in-process `mongomock` ([k6-loopback-summary.json](k6-loopback-summary.json)) recorded **8,463 requests**, **0 failures**, and **44.8 ms overall p95** (`health`: 45.7 ms, `jobs`: 42.8 ms, `job`: 45.1 ms).
