# HireTrack Software Testing Report

**CMPE 331 Software Engineering · 24 November 2026**
QA owner: Umut Ergin Kaya · Course coordination & backend/security remediation: Efe Emin Uzundemir · Quality and cloud operations: Emirhan Sandal

## 1. Scope and testing methodology

This report evaluates **UC-01 through UC-08** and all requirements in [HireTrack Requirements](../REQUIREMENTS.md) (**18 functional** and **9 non-functional**). Automated coverage and static analysis are pinned to `main` commit [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560) ([CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234)); hosted AWS EC2 staging performance and live browser/API verification ran on [`bb4903b`](https://github.com/bufubro-1/HireTrack/commit/bb4903b5a2fd5de74061882de08a9817f79c23d8) ([CI run 45412282239](https://github.com/bufubro-1/HireTrack/actions/runs/45412282239)) and [`06bcc09`](https://github.com/bufubro-1/HireTrack/commit/06bcc094bf51f64c8aeaa81b1b07026f1e55c82d) ([CI run 45424488382](https://github.com/bufubro-1/HireTrack/actions/runs/45424488382)). All tests used strictly synthetic records; AI outputs remain advisory with humans retaining final hiring decisions (`FR-10`).

The [Requirements Traceability Matrix](../tests/coverage/TRACEABILITY_MATRIX.md) maps **8/8 use cases** and **18/18 functional requirements** to executed automated evidence and documents the verification disposition for **9/9 non-functional requirements**. Runtime execution coverage is measured independently for both backend and frontend in [Code Coverage and Execution Evidence](../tests/coverage/CODE_COVERAGE.md).

## 2. Execution summary

| Evidence category | Tool / environment | Actual result |
|---|---|---|
| **Pinned CI — backend offline & BDD** | Python 3.12, `pytest` + `behave` (`e701465`) | **1,966 passed, 0 failed**, 42 opt-in skips; **10 features / 55 scenarios / 204 steps** passed (0 failed/skipped). |
| **Pinned CI — real MongoDB 7.0** | Python 3.12, standalone MongoDB 7.0 (`e701465`) | **2,007 passed, 0 failed**, 1 skip (opt-in Chromium browser journey). |
| **Pinned CI — frontend & infra** | Node 22.13, `pnpm 11.28.5`, `pytest`, `actionlint` (`06bcc09`) | **187 frontend tests** (14 files), lint, and build passed; **42 infra tests + 89 subtests** and `actionlint` passed. |
| **Backend code coverage** | Docker Python 3.12, `Coverage.py 7.17.5` (49 modules) | **95.40% statements** (4,111/4,309) and **88.93% branches** (1,133/1,274); **1,966 passed, 0 failed**. |
| **Frontend code coverage** | Docker Node 22.13, Vitest `3.2.7` + V8 (27 modules) | **95.82% statements/lines** (4,012/4,187), **86.22% branches** (1,603/1,859), **95.41% functions** (229/240); **187/187 passed**. |
| **SonarQube static analysis** | Community Build `26.11.0`, Scanner `8.5.0` (77 files, 10,984 NCLOC) | **Quality Gate PASSED (`OK`)**: **0 bugs (A)**, **0 vulnerabilities (A)** *(fixed `python:S6437` BLOCKER in [#235](https://github.com/bufubro-1/HireTrack/pull/235), upgrading security rating from **E** to **A**)*, **0 hotspots**, 4 non-blocking `MAJOR` regex code smells (A), 3.8% duplication. |
| **Security & penetration testing** | OWASP API Top 10 Pytest suite + **OWASP ZAP 2.17.0** (Docker stack) | All OWASP API Top 10 negative checks passed; ZAP active OpenAPI scan passed **118 rules (0 High, 0 Medium)**; ZAP SPA baseline passed **58 rules** and identified concrete Caddy edge-header hardening items. |
| **Performance — Hosted AWS EC2 (`k6`)** | Grafana k6 `v2.4.0` (`deploy/k6/metadata.k6.js`, 10 VUs, 5 min) on **`https://13.51.244.223`** (`bb4903b`) | **7,035 HTTPS requests**, **0 failures (`0.00%`)**, **100% checks**, **95.65 ms overall p95** (`health`: 95.06 ms, `jobs`: 95.81 ms, `job`: 95.72 ms — **>10x faster** than the `1,000 ms` `NFR-08` target). |
| **Performance — Local real MongoDB 7.0 (`k6`)** | Grafana k6 `v2.4.0`, containerized FastAPI + MongoDB 7.0 (`e701465`) | **8,946 requests**, **0 failures (`0.00%`)**, **4.15 ms overall p95** (isolating backend/DB latency from internet/TLS RTT). |
| **TDD evidence** | Git history + merged PR trail ([TDD_EVIDENCE.md](../tests/quality/TDD_EVIDENCE.md)) | Failing acceptance tests committed before implementation (`2cf631b`, 6 Oct; `4455f14`, 14 Oct) plus 10+ documented Red→Green→Refactor PRs (`#185`, `#194`, `#214`–`#218`, `#224`, `#226`, `#235`, `#237`, `#238`, `#240`). |
| **Hosted AWS EC2 staging QA (23–24 Nov)** | `https://13.51.244.223` (`9813023`, `bb4903b`, `06bcc09`) | Valid `Let's Encrypt YE1` TLS, `Server` header stripped, **8/8 anonymous protected routes `401`** (including `/audit-records` → `401`), synthetic PDF invalid-file recovery + upload, revocation open-draft save denial, and admin role mutation persistence verified. |

Dedicated artifact folders:
- **Coverage & Traceability (`docs/tests/coverage/`):** [TRACEABILITY_MATRIX.md](../tests/coverage/TRACEABILITY_MATRIX.md) · [CODE_COVERAGE.md](../tests/coverage/CODE_COVERAGE.md) · [coverage-linux-summary.json](../tests/coverage/coverage-linux-summary.json) · [coverage-frontend-summary.json](../tests/coverage/coverage-frontend-summary.json)
- **Non-Functional Tests (`docs/tests/non-func-tests/`):** [RESULTS.md](../tests/non-func-tests/RESULTS.md) · [SECURITY_AND_PENTEST.md](../tests/non-func-tests/SECURITY_AND_PENTEST.md) · [k6-hosted-staging-summary.json](../tests/non-func-tests/k6-hosted-staging-summary.json) · [k6-local-mongodb-summary.json](../tests/non-func-tests/k6-local-mongodb-summary.json) · [zap-local-summary.json](../tests/non-func-tests/zap-local-summary.json)
- **Code Quality & TDD (`docs/tests/quality/`):** [SONARQUBE.md](../tests/quality/SONARQUBE.md) · [sonar-evidence.json](../tests/quality/sonar-evidence.json) · [TDD_EVIDENCE.md](../tests/quality/TDD_EVIDENCE.md)

## 3. Important tests, results, and interpretation

### 3.1 Hosted vs. local performance comparison (`NFR-08` — `k6`)
- **Result:** Under identical `10 VU / 5 min` load (`deploy/k6/metadata.k6.js`), containerized FastAPI + real local MongoDB 7.0 delivered **4.15 ms p95** (8,946 requests, 0% errors), while hosted AWS EC2 (`eu-north-1`) behind Caddy HTTPS + MongoDB Atlas delivered **95.65 ms p95** (7,035 requests, 0% errors, max 398.31 ms).
- **Interpretation:** Comparing both measurements isolates the ~91 ms delta cleanly to public internet RTT + TLS + cross-region Atlas latency rather than application or query bottlenecks. All endpoints stay **more than 10x below** the `1,000 ms` `NFR-08` threshold with zero errors or timeouts.

### 3.2 SonarQube static analysis & `python:S6437` BLOCKER remediation
- **Result:** The initial SonarQube scan (`d4566d3`) raised one `BLOCKER` security vulnerability (`python:S6437` at `backend/app/recruitment.py:102` — static dummy bcrypt digest used for constant-work invalid-login checks), dropping `security_rating` to **E (5.0)**. [PR #235](https://github.com/bufubro-1/HireTrack/pull/235) replaced the static literal via TDD with a process-cached runtime random bcrypt digest (`bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())`). Re-scanning 77 files on `e701465` confirmed **0 bugs (A), 0 vulnerabilities (A), 0 security hotspots**, and Quality Gate `PASSED`.
- **Interpretation:** Static analysis directly improved production security posture without changing public login semantics or weakening timing-attack mitigation. The four remaining `typescript:S8786` client-side regex code smells are non-blocking maintainability items (authoritative validation runs server-side via Pydantic `EmailStr` bounded to 254 characters).

### 3.3 Security & penetration testing (OWASP API Top 10, OWASP ZAP 2.17.0, and live AWS IAM boundary)
- **Result:** Automated negative tests (`test_security_owasp_api.py`) verified server-side BOLA/IDOR, broken JWT (`alg: none`, wrong secret, expired, revoked), mass assignment (`extra="forbid"`), BFLA role isolation, NoSQL operator payloads, and upload-grant validation. Active **OWASP ZAP 2.17.0** OpenAPI probing passed **118 rules with 0 High and 0 Medium alerts** (the 2 Low `503` responses confirmed intentional fail-closed behavior for disabled candidate access). SPA baseline scanning passed **58 rules** and identified concrete defense-in-depth edge headers (`CSP`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`) tracked for `deploy/staging/Caddyfile`.
- **Interpretation & real cloud catch:** Combining automated regressions, dynamic ZAP scanning, and live staging verification proved end-to-end defense in depth—including catching two real defects live: (1) the 22 Nov missing `/audit-records` route (`404` → fixed in `#224` and verified live as `401` on 24 Nov), and (2) the 24 Nov AWS SES Sandbox IAM `AccessDenied` on recipient identity ARNs (`infra/aws/notification-sender.yml` granted only the sender ARN), where the API failed closed cleanly while surfacing the exact policy fix needed.

### 3.4 Functional integrity: PDF intake, revocation, and human decision boundary (`UC-02`, `UC-04`, `UC-05`, `UC-07`)
- **Result:** High statement/branch coverage across both backend (**95.40% / 88.93%**, 0 failures) and frontend (**95.82% / 86.22%**, 187/187 passed) is backed by 55/55 Behave BDD scenarios and 2,007 real-MongoDB integration tests. Live staging on 24 Nov verified invalid-file rejection without losing the application followed by valid synthetic PDF upload (`UC-02`), recruiter workflow transitions and filtering (`UC-04`/`UC-06`), **denial of a scorecard save from an already-open draft after interviewer revocation (`UC-05`)**, and persistent administrator role mutation (`UC-07`).
- **Interpretation:** Together, unit, BDD, real-MongoDB, and live cloud checks demonstrate that authorization, immutability, and human-in-the-loop hiring boundaries are enforced server-side rather than relying on UI hiding.

## 4. Honest disclosure of remaining open items

- **AWS SES Sandbox recipient IAM fix (`#90`, `#127`, `#172`):** Caught live on 24 Nov (`AccessDenied` on recipient ARN in SES Sandbox); candidate access was returned to fail-closed (`false`) pending a small `notification-sender.yml` recipient-ARN PR and brief re-test.
- **Live Gemini provider & worker enablement (`#99`, `#142`):** Diagnostic PR [#234](https://github.com/bufubro-1/HireTrack/pull/234) merged; second bounded live Gemini smoke run authorized (`#99`); staging worker remains disabled until provider verification completes.
- **Controlled staging rollback rehearsal (`#104`):** Authorized for the next short staging window; offline release-script & lock regressions (`42/42`) and real-MongoDB watchdog recovery tests pass in CI.
