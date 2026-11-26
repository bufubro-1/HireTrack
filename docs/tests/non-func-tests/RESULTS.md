# Non-functional test results

Submission branch `test_work` code baseline: [`06bcc09`](https://github.com/bufubro-1/HireTrack/commit/06bcc094bf51f64c8aeaa81b1b07026f1e55c82d) ([CI run 45424488382](https://github.com/bufubro-1/HireTrack/actions/runs/45424488382)); hosted EC2 public metadata k6 ran on [`bb4903b`](https://github.com/bufubro-1/HireTrack/commit/bb4903b5a2fd5de74061882de08a9817f79c23d8) ([CI run 45412282239](https://github.com/bufubro-1/HireTrack/actions/runs/45412282239)); coverage and SonarQube baselines are pinned to [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560) ([CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234)). See the [Software Testing Report](../../CMPE331/SOFTWARE_TESTING_REPORT.md) for cross-cutting analysis and [Security Testing and Penetration Assessment](SECURITY_AND_PENTEST.md) for full OWASP API Top 10 and authenticated OWASP ZAP 2.17.0 details.

## 1. Non-functional evidence summary

| Area | Executed evidence | Limitation or open disposition |
|---|---|---|
| **Performance — Hosted AWS EC2 (`NFR-08`)** | Grafana k6 `v2.4.0` (`deploy/k6/metadata.k6.js`, 10 VUs, 5 min) against **`https://13.51.244.223`** (`bb4903b`, Caddy HTTPS + MongoDB Atlas): **7,035 requests, 0 failures (`0.00%`), 100% checks, 95.65 ms overall p95** (`<= 1,000 ms` target). [k6-hosted-staging-summary.json](k6-hosted-staging-summary.json). | Covers the 3 public read-only metadata endpoints over internet TLS + Atlas. Live Gemini provider latency remains gated under [#99](https://github.com/bufubro-1/HireTrack/issues/99). |
| **Performance — Expanded 13-endpoint authenticated read/write (`NFR-08`)** | Grafana k6 `v2.4.0` (`deploy/k6/authenticated_workflow.k6.js`, 10 VUs = 8 workflow + 2 login, 3 min) against containerized FastAPI (`06bcc09`) + real **MongoDB 7.0**: **29,908 requests (`155.70 req/s`), 0 failures (`0.00%`), 100% checks, 13.36 ms overall p95** (non-bcrypt routes `8.16–17.97 ms` p95; bcrypt `POST /v1/auth/login` `268.39 ms` p95). [k6-authenticated-workflow-summary.json](k6-authenticated-workflow-summary.json). | Executed against isolated local Docker FastAPI + real MongoDB 7.0 so synthetic writes do not pollute staging Atlas. Adding the observed ~91 ms internet/TLS/Atlas RTT delta projects all 13 endpoints well under `1,000 ms` p95 on hosted staging. |
| **Authentication & authorization (`NFR-03`, `NFR-04`)** | [CI 45424488382](https://github.com/bufubro-1/HireTrack/actions/runs/45424488382) passed [OWASP API Top 10 negative checks](../../../backend/tests/requirements/test_security_owasp_api.py), [JWT & runtime dummy-bcrypt checks](../../../backend/tests/test_recruitment_read.py), [NFR-03 auth](../../../backend/tests/requirements/test_nfr03_authentication.py), [scoped audit reads](../../../backend/tests/test_audit_read.py), [workflow RBAC](../../../backend/tests/requirements/test_uc04_pipeline.py), and [scorecard revocation](../../../backend/tests/requirements/test_uc05_scorecards.py). | Verified locally, in CI, and via 24 Nov live staging revocation/role-mutation/anonymous-denial checks. |
| **Penetration testing (OWASP ZAP 2.17.0)** | [Security & Pentest Assessment](SECURITY_AND_PENTEST.md) & [zap-local-summary.json](zap-local-summary.json): **authenticated** OpenAPI scan (Bearer JWT + seeded ObjectIds) sent **7,815 requests across 22 `2xx` endpoints**, `0` × `500`, **118 rules passed (0 High / 0 Medium)**; unauthenticated API baseline passed **118 rules**; SPA baseline passed **58 rules**. | Executed against isolated local Docker stack (`FastAPI + MongoDB 7.0 + built SPA`). Defense-in-depth `deploy/staging/Caddyfile` security headers ([#255](https://github.com/bufubro-1/HireTrack/issues/255)) are implemented and validated locally via `caddy validate` + [`test_caddy_security_headers.py`](../../../infra/aws/tests/test_caddy_security_headers.py), pending live EC2 release verification. Active scanning against AWS Free Tier host is excluded. |
| **TLS, headers, and anonymous access (24 Nov live)** | Live check on `https://13.51.244.223` (`bb4903b`) confirmed valid `Let's Encrypt YE1` TLS (`notAfter=Nov 29 08:52:48 2026 GMT`), HTTP→HTTPS `301`, `HTTP/2 200` with `Server` header stripped (`header -Server`), and **8/8 anonymous protected routes returning `401`** (including `/v1/applications/.../audit-records` → `401`). | The 24 Nov live SES sandbox recipient-ARN IAM defect **merged in [PR #247](https://github.com/bufubro-1/HireTrack/pull/247)** (`703836c`); live staging re-test and Atlas `notification_events` runtime privilege approval remain open under [#90](https://github.com/bufubro-1/HireTrack/issues/90). |
| **Privacy and secret hygiene (`NFR-05`)** | CI passed [current-tree secret hygiene](../../../infra/aws/tests/test_secret_hygiene.py), [sanitized provider audit](../../../backend/tests/ai/test_provider_and_audit.py), and [notification privacy](../../../backend/tests/requirements/test_uc08_notifications.py). | Covers tracked content and exercised output boundaries. Historical exposure and live log rules follow `SECURITY.md`. |
| **Processing resilience (`NFR-06`)** | Standalone MongoDB 7.0 CI job (`06bcc09`) passed **2,016 tests** (1 opt-in browser skip), including [worker claim/publication](../../../backend/tests/test_local_mongodb_worker.py), [watchdog recovery](../../../backend/tests/test_local_mongodb_watchdog.py), and [failure preservation](../../../backend/tests/requirements/test_nfr06_processing_resilience.py). | Real database evidence covers isolated MongoDB 7.0. Live worker enablement (`#142`) and controlled rollback rehearsal (`#104`) remain tracked separately. |
| **Deployment and configuration (`NFR-09`)** | CI (`06bcc09`) passed **42 infrastructure tests + 89 subtests** (`actionlint` passed). Subsequent `main` (`703836c`, after `#247`) passed **42 infra tests + 90 subtests**. | Automated OIDC deploy remains restricted by AWS Free Plan IAM OIDC limits ([#102](https://github.com/bufubro-1/HireTrack/issues/102#issuecomment-7063720302)). |
| **Code quality (SonarQube)** | [SonarQube Analysis & Mitigation](../quality/SONARQUBE.md) — `python:S6437` BLOCKER fixed in [#235](https://github.com/bufubro-1/HireTrack/pull/235) and re-scanned on `e701465` (**0 bugs, 0 vulnerabilities, `security_rating: A`, Quality Gate PASSED**). | Four non-blocking `typescript:S8786` client regex code smells documented with owner disposition. |

---

## 2. Performance testing (`NFR-08`)

All k6 workloads enforce `p(95) <= 1,000 ms` overall and per endpoint, `http_req_failed rate == 0`, and `checks rate == 1`, executed with pinned Grafana k6 **v2.4.0** (`grafana/k6@sha256:3d8e5c7f1d53ec59408c2ffbd9943602a0985ffcbd4a2430ec00f3ffca89796e`).

### 2.1 Expanded 13-endpoint authenticated read/write benchmark (`06bcc09` — 25 November 2026)

To test beyond the three public read-only metadata routes, [`deploy/k6/authenticated_workflow.k6.js`](../../../deploy/k6/authenticated_workflow.k6.js) ran two concurrent scenarios totaling **10 virtual users for 3 minutes** against containerized FastAPI/Uvicorn (`06bcc09`) backed by real **MongoDB 7.0** (with prepared runtime & audit indexes):
- **`authenticated_workflow` (8 VUs):** 12 routes per iteration covering public reads, JWT identity, requisition listing, **candidate application write (`POST /v1/applications`)**, **combined filtered/paginated staff list (`GET /v1/applications?limit=20&job_id=...&state=Applied`)**, application detail, **human pipeline transition write (`POST /v1/applications/{id}/transitions`, `Applied → Screened`)**, canonical audit read, notification-event read, and administrator user list.
- **`staff_login` (2 VUs):** concurrent `POST /v1/auth/login` measuring CPU-bound bcrypt (work factor 12) + JWT issuance under active API traffic.

**Result (`exit 0`, all 16 thresholds PASSED):** **29,908 HTTP requests** (`155.70 req/s`, `2,681` complete iterations), **0 failures (`0.00%`)**, **29,906 / 29,906 checks passed (`100.00%`)**, **13.36 ms overall p95** (avg `8.44 ms`, p99 `26.95 ms`, max `580.10 ms`). Exported metrics: [k6-authenticated-workflow-summary.json](k6-authenticated-workflow-summary.json).

| Endpoint | Method & Category | Avg (ms) | p95 (ms) | p99 (ms) | Max (ms) | Threshold (`<= 1,000 ms`) |
|---|---|---:|---:|---:|---:|---|
| `/v1/auth/login` | `POST` — bcrypt + JWT auth | 255.51 | **268.39** | 309.42 | 580.10 | **PASS** |
| `/v1/health` | `GET` — public DB health ping | 7.26 | **17.97** | 25.36 | 87.19 | **PASS** |
| `/v1/requisitions?limit=20` | `GET` — recruiter protected read | 8.16 | **14.48** | 17.66 | 31.62 | **PASS** |
| `/v1/jobs?limit=20` | `GET` — public published list | 6.05 | **13.83** | 17.94 | 40.06 | **PASS** |
| `/v1/applications/{id}/transitions` | `POST` — human write (`Applied → Screened`) | 8.19 | **13.46** | 17.36 | 149.65 | **PASS** |
| `/v1/applications` | `POST` — candidate submission write | 7.70 | **13.45** | 17.55 | 92.22 | **PASS** |
| `/v1/applications?limit=20&job_id=...&state=Applied` | `GET` — filtered & paginated staff query | 8.36 | **13.27** | 18.72 | 146.26 | **PASS** |
| `/v1/applications/{id}/audit-records` | `GET` — scoped canonical audit read | 7.06 | **12.11** | 15.32 | 33.10 | **PASS** |
| `/v1/applications/{id}` | `GET` — scoped application detail | 6.80 | **11.58** | 16.21 | 105.99 | **PASS** |
| `/v1/auth/me` | `GET` — JWT session verification | 5.85 | **10.97** | 13.71 | 38.32 | **PASS** |
| `/v1/jobs/{id}` | `GET` — public job detail | 5.17 | **10.90** | 13.52 | 28.88 | **PASS** |
| `/v1/applications/{id}/notification-events` | `GET` — candidate-safe notification feed | 5.90 | **10.26** | 12.88 | 42.08 | **PASS** |
| `/v1/users` | `GET` — admin RBAC user list | 4.06 | **8.16** | 10.49 | 41.77 | **PASS** |

**Engineering analysis of the 13-endpoint workload:**
1. **Bcrypt dominates CPU cost as designed:** `POST /v1/auth/login` (`268.39 ms` p95) is ~20× slower than every database-backed route because bcrypt work-factor 12 intentionally burns ~250 ms of CPU per verification to resist brute-force attacks. Separating login concurrency from steady-state JWT requests (which verify HMAC-SHA256 in `<11 ms` p95 at `/v1/auth/me`) confirms that normal authenticated sessions do not suffer bcrypt contention, whereas high login bursts on a single Uvicorn worker would become the first scaling bottleneck.
2. **Write & filtered-query scalability:** Over the 3-minute run, the workload inserted and transitioned **~2,470 synthetic applications** in MongoDB 7.0 (`POST /v1/applications` p95 `13.45 ms`, optimistic-locked `POST /transitions` p95 `13.46 ms`) while `GET /v1/applications?limit=20&job_id=...&state=Applied` stayed at **13.27 ms p95**, validating indexed keyset pagination and atomic conditional updates under write contention.
3. **Zero contention errors:** Every optimistic-locking transition and canonical audit/notification read succeeded with `0.00%` error rate across nearly 30,000 requests.

### 2.2 Hosted AWS EC2 staging benchmark (`https://13.51.244.223`, release `bb4903b` — 24 November 2026)

Unmodified [`deploy/k6/metadata.k6.js`](../../../deploy/k6/metadata.k6.js) (10 VUs, 5 minutes) ran over the public internet against **hosted AWS EC2 (`eu-north-1`) + Caddy Let's Encrypt HTTPS + nginx + FastAPI + MongoDB Atlas** inside the authorized 24 November staging window ([#144](https://github.com/bufubro-1/HireTrack/issues/144#issuecomment-7135646322)). **All thresholds passed (`exit 0`).**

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

### 2.3 Local metadata baseline (`e701465`) & loopback dry run (`d4566d3`)

- **Local real MongoDB 7.0 metadata baseline (`e701465`, 24 Nov):** Running `deploy/k6/metadata.k6.js` locally against containerized FastAPI + MongoDB 7.0 recorded **8,946 requests**, **0 failures (`0.00%`)**, and **4.15 ms overall p95** (`health`: 4.25 ms, `jobs`: 4.15 ms, `job`: 3.99 ms) — [k6-local-mongodb-summary.json](k6-local-mongodb-summary.json). Comparing `95.65 ms` (hosted EC2) vs `4.15 ms` (local MongoDB 7.0) isolates **~91.5 ms** to public internet RTT, TLS, and Atlas network latency, leaving >90% headroom below `1,000 ms`.
- **Earlier Windows loopback dry run (`d4566d3`, mongomock):** **8,463 requests**, **0 failures**, **44.8 ms overall p95** — [k6-loopback-summary.json](k6-loopback-summary.json).
