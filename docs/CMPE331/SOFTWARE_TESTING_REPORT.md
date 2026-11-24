# HireTrack Software Testing Report

**CMPE 331 Software Engineering · 24 November 2026**
QA owner: Umut Ergin Kaya · Course coordination & backend/security remediation: Efe Emin Uzundemir · Quality and operations: Emirhan Sandal

## 1. Scope and method

This report covers **UC-01 through UC-08** and all requirements in [HireTrack Requirements](../REQUIREMENTS.md) (18 functional, 9 non-functional). The application and automated test baseline is pinned to `main` commit [`e701465`](https://github.com/bufubro-1/HireTrack/commit/e701465d33033f7564b899fa29692e8617a60560) (verified by [GitHub CI run 45345224234](https://github.com/bufubro-1/HireTrack/actions/runs/45345224234)). The PM-led base-staging session used deployed source `9813023770e6bcc00445dfa365c38c44e26170d2`. All tests used strictly synthetic records; AI assessments remain advisory with humans retaining all hiring/rejection decisions (`FR-10`).

The [Requirements Traceability Matrix](../tests/coverage/TRACEABILITY_MATRIX.md) maps **8/8 use cases** and **18/18 functional requirements** to executed automated evidence and assigns an explicit verification disposition to **9/9 non-functional requirements**. Runtime execution coverage is measured separately for both backend and frontend in [Code Coverage and Execution Evidence](../tests/coverage/CODE_COVERAGE.md).

## 2. Execution summary (`e701465`)

| Evidence category | Executed tool / environment | Actual result |
|---|---|---|
| **Pinned CI — backend offline & BDD** | Python 3.12, `pytest` + `behave` | **1,966 passed, 0 failed**, 42 opt-in skips; **10 features / 55 scenarios / 204 steps** passed (0 failed/skipped). |
| **Pinned CI — real MongoDB 7.0** | Python 3.12, standalone MongoDB 7.0 | **2,007 passed, 0 failed**, 1 skip (opt-in Chromium browser journey). |
| **Pinned CI — frontend & infra** | Node 22.13, `pnpm 11.28.5`, `pytest`, `actionlint` | **187 frontend tests** (14 files), lint, and production build passed; **38 infra tests + 89 subtests** and `actionlint` passed. |
| **Backend code coverage** | Docker Python 3.12, `Coverage.py 7.17.5` (49 modules) | **95.40% statements** (4,111/4,309) and **88.93% branches** (1,133/1,274); **1,966 passed, 0 failed**. |
| **Frontend code coverage** | Docker Node 22.13, Vitest 3.2.7 + V8 (27 modules) | **95.82% statements/lines** (4,012/4,187), **86.22% branches** (1,603/1,859), **95.41% functions** (229/240); **187/187 passed**. |
| **SonarQube static analysis** | Community Build `26.11.0`, Scanner `8.5.0` (77 files, 10,984 NCLOC) | **Quality Gate PASSED (`OK`)**: **0 bugs (A)**, **0 vulnerabilities (A)** *(fixed `python:S6437` BLOCKER in [#235](https://github.com/bufubro-1/HireTrack/pull/235))*, **0 hotspots**, 4 non-blocking `MAJOR` regex code smells (A), 3.8% duplication. |
| **Security & penetration testing** | OWASP API Top 10 Pytest suite + **OWASP ZAP 2.17.0** (Docker stack) | All OWASP API Top 10 negative checks passed; ZAP active OpenAPI scan passed **118 rules (0 High, 0 Medium)**; ZAP SPA baseline passed **58 rules** and identified concrete Caddy edge-header hardening items. |
| **Performance testing (k6)** | Grafana k6 `v2.4.0` (`deploy/k6/metadata.k6.js`, 10 VUs, 5 min) | **Real MongoDB 7.0 + FastAPI:** **8,946 requests**, **0 failures (0.00%)**, **4.15 ms overall p95** (`health`: 4.25 ms, `jobs`: 4.15 ms, `job`: 3.99 ms — target `<= 1,000 ms`). Earlier Windows `mongomock` dry run: 8,463 reqs, 0 failures, 44.8 ms p95. |
| **TDD evidence** | Git history + merged PR trail ([TDD_EVIDENCE.md](../tests/quality/TDD_EVIDENCE.md)) | Failing acceptance tests committed before implementation (`2cf631b`, 6 Oct; `4455f14`, 14 Oct) plus 10 documented Red→Green→Refactor PRs (`#185`, `#194`, `#214`–`#218`, `#224`, `#226`, `#235`). |
| **PM-led base staging QA (23 Nov)** | `https://13.51.244.223` (source `9813023`) | **12 passing HTTP smoke checks** (TLS valid, anonymous `401`) and **16 passing browser checkpoints**; EC2 stop verified at 23:59:52 Europe/Istanbul. |

Supporting artifacts: [Traceability Matrix](../tests/coverage/TRACEABILITY_MATRIX.md) · [Code Coverage](../tests/coverage/CODE_COVERAGE.md) · [Non-Functional Results](../tests/non-func-tests/RESULTS.md) · [Security & Pentest Assessment](../tests/non-func-tests/SECURITY_AND_PENTEST.md) · [SonarQube Analysis](../tests/quality/SONARQUBE.md) · [TDD Evidence](../tests/quality/TDD_EVIDENCE.md).

## 3. Functional test coverage and interpretation

- **Requisitions & intake (`UC-01`, `UC-02`):** Automated suites enforce draft/publish/close authorization, PDF MIME/size/magic-byte validation, upload-grant expiry/retry ceilings, and failure preservation without deleting applications. Staging verified a synthetic application/PDF receipt and recruiter visibility; exact-version S3 inspection and hosted invalid-file replacement remain under [#106](https://github.com/bufubro-1/HireTrack/issues/106).
- **Advisory AI, human workflow & scorecards (`UC-03`, `UC-04`, `UC-05`):** Automated tests verify structured criteria/evidence, unverified-input suppression (`latest_run` / `last_successful` in [#217](https://github.com/bufubro-1/HireTrack/pull/217)), denial of AI-initiated `Offer`/`Rejected` transitions, idempotent transition replay, immutable 4-criterion scorecards, linked reopening, and interviewer revocation. Staging observed allowed transitions, scorecard version history, and access loss after revocation.
- **Filtering, administration & notifications (`UC-06`, `UC-07`, `UC-08`):** Real-MongoDB integration tests verify combined filters, stable keyset cursors, cross-page role scope, admin-only user/role mutations, scoped canonical audit reads ([#224](https://github.com/bufubro-1/HireTrack/pull/224)), bounded notification retry, and candidate-safe bodies.

## 4. Static analysis, security, penetration & performance remediation

1. **SonarQube `python:S6437` BLOCKER resolved:** Baseline scan (`d4566d3`) flagged a static dummy bcrypt digest at `backend/app/recruitment.py:102` (`security_rating: E`). [PR #235](https://github.com/bufubro-1/HireTrack/pull/235) replaced it via TDD with a process-cached runtime random bcrypt digest (`bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())`), raising `security_rating` from **E (5.0) to A (1.0)** with **0 vulnerabilities** and **0 bugs** on the `e701465` re-scan. Four remaining `typescript:S8786` client-side regex code smells are documented as non-blocking maintainability follow-ups (server-side Pydantic `EmailStr` remains authoritative).
2. **OWASP API Top 10 & OWASP ZAP 2.17.0 penetration assessment:** Automated negative tests (`test_security_owasp_api.py`) verified BOLA/IDOR, broken JWT (`alg: none`, wrong key, expired, revoked), mass assignment (`extra="forbid"`), BFLA role isolation, NoSQL operator injection, and upload-grant enforcement. Active ZAP OpenAPI probing across all routes passed **118 rules with 0 High and 0 Medium alerts** (2 Low `503` alerts confirmed expected fail-closed behavior for disabled `CANDIDATE_ACCESS_ENABLED=false`). ZAP SPA baseline scanning confirmed staging's `server_tokens off` + Caddy `header -Server` suppress version banners, and identified explicit staging edge-header hardening (`CSP`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`) tracked as a follow-up for `deploy/staging/Caddyfile` under [#103](https://github.com/bufubro-1/HireTrack/issues/103).
3. **Performance (k6):** Running `deploy/k6/metadata.k6.js` against containerized FastAPI + real MongoDB 7.0 delivered **4.15 ms p95** across 8,946 requests with zero errors—well below the `1,000 ms` `NFR-08` target.

## 5. Honest disclosure of remaining open items

- **Hosted EC2 staging k6 & live AI timing ([#103](https://github.com/bufubro-1/HireTrack/issues/103), [#144](https://github.com/bufubro-1/HireTrack/issues/144)):** `NOT RUN` — awaits an authorized EC2 staging runtime window coordinated with `@Emoli22` (host verified stopped after 23 Nov QA).
- **Independent same-release cloud acceptance ([#106](https://github.com/bufubro-1/HireTrack/issues/106)):** Open — 23 Nov checks were PM-led; independent execution of hosted mutations, combined-filter pagination, and exact-version S3/SES/worker gates remains tracked under `#106` and `#99`.
- **Live Gemini adapter acceptance ([#99](https://github.com/bufubro-1/HireTrack/issues/99)):** First bounded live smoke run verified model discovery (`200`) but hit provider `503`/45 s timeouts before profile completion; diagnostic improvement PR [#234](https://github.com/bufubro-1/HireTrack/pull/234) is under review.
