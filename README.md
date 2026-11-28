# HireTrack — AI-Assisted Applicant Tracking System

HireTrack is a human-centered, AI-assisted applicant tracking system (ATS). It provides structured job requisition management, candidate application intake with presigned Amazon S3 resume uploads, advisory AI resume/profile assessments, role-scoped recruitment pipeline transitions, immutable interview scorecards, atomic embedded audit metadata with canonical `audit_records` materialization and audited read access (`#89`), and candidate-safe Amazon SES status notifications.

> **Human-in-the-Loop Decision Boundary:** AI assessments in HireTrack are strictly advisory. They surface structured criteria coverage, evidence excerpts, uncertainty, and parsing anomalies to recruiters and hiring managers, and **never** autonomously hire, reject, or initiate `Offer` or `Rejected` pipeline transitions.

---

## 1. Implemented Capabilities (`UC-01` – `UC-08`)

| Use Case | Primary Requirements | Implemented Scope |
|---|---|---|
| **UC-01** — Job Requisitions | `FR-01`, `FR-02`, `FR-16`, `FR-18` | Recruiter/Administrator draft creation, publication, update, and closure with server-side RBAC, public published-job discovery, and atomic embedded audit metadata with canonical `audit_records` materialization (`#89`). |
| **UC-02** — Application Intake, Resume Upload & Candidate Access | `FR-03`, `FR-04`, `FR-05`, `FR-16`, `FR-18` | Public candidate intake, presigned S3 upload grants with exact object-version/SHA-256/size verification, and challenge-code-authenticated candidate own-status sessions. |
| **UC-03** — Advisory AI Assessment | `FR-06`, `FR-07`, `FR-08`, `FR-10`, `FR-18` | Durable outbox/worker processing with lease/fencing tokens, bounded HTTPX Gemini transport, explicit uncertainty/failure states, separate active-attempt vs. last-published result projections, and opt-in advisory Atlas `$vectorSearch` semantic matching (`#100`). |
| **UC-04** — Human Recruitment Pipeline | `FR-09`, `FR-10`, `FR-15`, `FR-16`, `FR-18` | Validated transitions across the 25-pair workflow state matrix (`Applied`, `Screening`, `Interview`, `Offer`, `Rejected`) with atomic `expected_state` concurrency preconditions and mandatory human authorization for `Offer` and `Rejected`. |
| **UC-05** — Interviewer Assignments & Scorecards | `FR-12`, `FR-13`, `FR-14`, `FR-16`, `FR-18` | Assignment and revocation of interviewers per application, draft scorecard editing, and immutable versioned scorecard submissions. |
| **UC-06** — Scoped Filtering & Pagination | `FR-11`, `FR-16` | Role-scoped application listing (organization-wide for Recruiter/Hiring Manager/Administrator; assigned-only for Interviewer), multi-criteria filtering, keyset `cursor` + `limit` pagination, and audited administrator reads. |
| **UC-07** — User & Role Administration | `FR-16`, `FR-17`, `FR-18` | Interactive CLI initial administrator bootstrap (`python -m app.bootstrap_admin`), internal staff user creation, role assignment, and account activation/deactivation. |
| **UC-08** — Candidate-Safe Status Notifications | `FR-15`, `FR-18` | Sanitized notification event materialization on pipeline transitions, bounded SES dispatch with retry/throttling boundaries, exclusion of confidential AI/internal notes, and operator reconciliation. |

---

## 2. System Architecture & Technology Stack

- **Frontend (`frontend/`):** React 19, TypeScript 5.7, Vite 6, Tailwind CSS 4, Zustand, React Router 7, Axios, Vitest & React Testing Library (`Node 22.13.0`, `pnpm 11.28.5`). Served in staging as a static bundle via Nginx with an explicit SPA route allow-list and `/v1` reverse proxy.
- **Backend API & Workers (`backend/`):** Python 3.12, FastAPI, Pydantic v2 (`pydantic-settings`), PyMongo (`MongoDB 7.0` / MongoDB Atlas), Boto3 (Amazon S3 & SES), HTTPX (Gemini API transport), Pytest, Behave (BDD), and Ruff.
- **Data & Cloud Infrastructure (`infra/aws/`, `deploy/staging/`):**
  - **MongoDB Atlas:** Primary document store with explicit runtime index verification (`python -m app.prepare_runtime_indexes --check`) before the API container accepts traffic.
  - **AWS (`eu-north-1`, Stockholm):** CloudFormation-managed private S3 resume bucket with versioning and TLS-only policies ([`infra/aws/resume-storage.yml`](infra/aws/resume-storage.yml)), Arm64 EC2 runtime host with SSM Session Manager and CloudWatch log groups ([`infra/aws/runtime-host.yml`](infra/aws/runtime-host.yml)), immutable Amazon ECR repositories, KMS-encrypted SSM Parameter Store `SecureString` secrets delivered to `0600` `tmpfs` ([`deploy/staging/write-runtime-env.sh`](deploy/staging/write-runtime-env.sh)), and Caddy TLS termination ([`compose.https.yaml`](compose.https.yaml), [`compose.staging.yaml`](compose.staging.yaml)).

---

## 3. Course Deliverables & Documentation Index

Start with the full **[Documentation Index](docs/README.md)** for detailed architecture records, decisions, and weekly reports:

| Deliverable / Artifact | Primary Source |
|---|---|
| Course Syllabus & Deadlines | [`docs/CMPE331/syllabus.md`](docs/CMPE331/syllabus.md) |
| Project Charter & Scope Boundaries | [`docs/CMPE331/CHARTER.md`](docs/CMPE331/CHARTER.md) |
| Requirements, Use Cases & Specification | [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md), [`docs/requirements/USE_CASES.md`](docs/requirements/USE_CASES.md), [`docs/planning/REQUIREMENTS_SPECIFICATION.md`](docs/planning/REQUIREMENTS_SPECIFICATION.md) |
| Requirements Analysis Report & Models | [`docs/CMPE331/REQUIREMENTS_ANALYSIS_REPORT.md`](docs/CMPE331/REQUIREMENTS_ANALYSIS_REPORT.md), [`docs/ANALYSIS.md`](docs/ANALYSIS.md), [`docs/analysis/`](docs/analysis/) |
| Software Design Report (`SDD-01`) & UML Source | [`docs/CMPE331/SOFTWARE_DESIGN_REPORT.md`](docs/CMPE331/SOFTWARE_DESIGN_REPORT.md), [`docs/design/README.md`](docs/design/README.md) |
| Software Testing Report (`DEL-09`) & Traceability | [`docs/CMPE331/SOFTWARE_TESTING_REPORT.md`](docs/CMPE331/SOFTWARE_TESTING_REPORT.md), [`docs/tests/coverage/TRACEABILITY_MATRIX.md`](docs/tests/coverage/TRACEABILITY_MATRIX.md), [`docs/tests/coverage/CODE_COVERAGE.md`](docs/tests/coverage/CODE_COVERAGE.md) |
| OpenAPI 3.1 Contract | [`api/openapi.yaml`](api/openapi.yaml) |
| AI/PDF Boundaries, Schema & Canonical Audit | [`docs/ai/AI_PDF_BOUNDARIES.md`](docs/ai/AI_PDF_BOUNDARIES.md), [`docs/ai/PROFILE_ASSESSMENT_SCHEMA.md`](docs/ai/PROFILE_ASSESSMENT_SCHEMA.md), [`docs/architecture/CANONICAL_AUDIT_DELIVERY.md`](docs/architecture/CANONICAL_AUDIT_DELIVERY.md) |
| Staging Deployment Record & Release Runbook | [`docs/operations/STAGING_DEPLOYMENT_RECORD.md`](docs/operations/STAGING_DEPLOYMENT_RECORD.md), [`docs/operations/EC2_RELEASE_RUNBOOK.md`](docs/operations/EC2_RELEASE_RUNBOOK.md) |
| Team Governance, Decisions & Weekly Evidence | [`docs/PERSONEL_PLAN.md`](docs/PERSONEL_PLAN.md), [`docs/decisions.md`](docs/decisions.md), [`docs/reports/`](docs/reports/) |
| Agent Guidelines, Remediation & Security Policy | [`AGENTS.md`](AGENTS.md), [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md), [`AUDIT.md`](AUDIT.md), [`HireTrack_CMPE331_REMEDIATION_TODO.md`](HireTrack_CMPE331_REMEDIATION_TODO.md) |

---

## 4. Local Development Setup

### Prerequisites
- **Python 3.12** (backend and CI use hash-locked dependencies compiled for Python 3.12)
- **Node.js 22.13.0** and **pnpm 11.28.5** (via `corepack enable`)
- **MongoDB 7.0** (local standalone loopback instance or MongoDB Atlas development database with synthetic data only)

### Backend Setup (`backend/`)

`backend/requirements.txt` defines direct dependency ranges, while `backend/requirements.lock` pins exact tested versions and SHA-256 hashes (installed in both CI and container builds via `--require-hashes`):

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --require-hashes -r requirements.lock
cp .env.example .env
```

Edit `backend/.env` locally (this file is git-ignored; never commit real credentials):
- Set `MONGODB_URI` to your local loopback MongoDB (`mongodb://127.0.0.1:27017`) or development Atlas URI.
- Set `JWT_SECRET` to a unique random secret of at least 32 bytes for live authentication.

Prepare the required runtime indexes and (optionally, in an interactive TTY) bootstrap an initial synthetic administrator account:

```bash
python -m app.prepare_runtime_indexes --prepare
python -m app.bootstrap_admin --email admin@example.test --display-name "Synthetic Admin"
uvicorn app.main:app --reload --port 8000
```

Available local endpoints:
- `GET http://localhost:8000/v1/health` — API and database connectivity status
- `GET http://localhost:8000/v1` — Versioned API root metadata
- `http://localhost:8000/docs` — Interactive OpenAPI documentation

### Frontend Setup (`frontend/`)

```bash
cd frontend
pnpm install --frozen-lockfile
cp .env.example .env
pnpm dev
```

By default, set `VITE_API_BASE_URL=http://localhost:8000/v1` and `VITE_USE_MOCKS=false` in `frontend/.env` to connect to the local FastAPI backend.

---

## 5. Running Tests, Coverage & Quality Checks

All automated checks run in GitHub Actions ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) across four jobs (`backend-foundation`, `backend-mongodb`, `frontend-quality`, and `infra-static`).

### Backend Offline Suite, Requirement Tests & BDD (`backend/`)

```bash
cd backend

# Syntax and undefined-name lint check
python -m ruff check --select E9,F63,F7,F82 app tests

# Full offline unit & requirement-mapped test suite (2,390 tests collected; opt-in MongoDB/Atlas/browser tests skipped offline)
python -m pytest tests -q -rs

# Focused UC-01..UC-08 and NFR requirement test modules
python -m pytest tests/requirements -q -rs

# Automated Behave BDD acceptance scenarios (10 features / 58 scenarios / 216 steps)
python -m behave tests/bdd/features --tags @automated --format progress --no-snippets
```

### Opt-In Local MongoDB Integration & Playwright Browser E2E (`backend/`)

The real-MongoDB integration tests accept **only** a loopback (`127.0.0.1` / `localhost`) URI and write exclusively synthetic records to isolated `hiretrack_synthetic_*` databases:

```bash
cd backend
HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 python -m pytest tests -q -rs
```

To run the opt-in Chromium → Vite → FastAPI → local MongoDB end-to-end journey:

```bash
cd backend
python -m pip install playwright==1.64.1 && python -m playwright install chromium
HIRETRACK_RUN_BROWSER_TEST=1 HIRETRACK_TEST_MONGO_URI=mongodb://127.0.0.1:27017 \
  python -m pytest tests/e2e/test_recruitment_browser.py -q
```

### Frontend Unit Tests, Lint & Production Build (`frontend/`)

```bash
cd frontend
pnpm test
pnpm lint
pnpm build
```

### Infrastructure, Release Script & Secret-Hygiene Checks (`infra/aws/tests/`)

```bash
python -m pytest infra/aws/tests -q
```

### Code Coverage & TDD Evidence Summary

- **Code coverage:** Measured on pinned baseline `e701465` across all 49 modules in `backend/app` at **95.40% statements (4,111 / 4,309)** and **88.93% branches (1,133 / 1,274)**, and across all 27 modules in `frontend/src` at **95.82% statements/lines (4,012 / 4,187)** and **86.22% branches (1,603 / 1,859)**; see [`docs/tests/coverage/CODE_COVERAGE.md`](docs/tests/coverage/CODE_COVERAGE.md) and [`docs/CMPE331/SOFTWARE_TESTING_REPORT.md`](docs/CMPE331/SOFTWARE_TESTING_REPORT.md).
- **TDD, fault-injection & mutation sensitivity evidence:** New capabilities and defect fixes follow test-first development with synthetic negative/authorization cases, fault-injected BDD step verification, and isolated implementation-mutation sensitivity checks; see [`docs/tests/quality/TDD_EVIDENCE.md`](docs/tests/quality/TDD_EVIDENCE.md) and [`docs/CMPE331/SOFTWARE_TESTING_REPORT.md`](docs/CMPE331/SOFTWARE_TESTING_REPORT.md).

---

## 6. Security, Versioning & Deployment Pipeline

- **No committed secrets:** Tracked files contain only synthetic fixtures and `.env.example` templates, enforced on every PR by [`infra/aws/tests/test_secret_hygiene.py`](infra/aws/tests/test_secret_hygiene.py). Runtime secrets are delivered from pinned AWS SSM Parameter Store `SecureString` versions into `0600` `tmpfs` (`/run/hiretrack/api.env`). See [`SECURITY.md`](SECURITY.md) for the complete policy and the 16 October 2026 (`a539c6a` → `15de946`) historical incident remediation record.
- **Versioning approach:** Semantic Versioning milestone tags (`v0.2.0-rc1` tagged; `v1.0.0` at `#77` release freeze), `/v1` OpenAPI contract versioning, immutable ECR `<git-sha>` tags + `@sha256:` image digests, and hash-locked dependency manifests. See [`CONTRIBUTING.md`](CONTRIBUTING.md#versioning-and-release-approach).
- **Deployment pipeline:** [`.github/workflows/deploy-staging.yml`](.github/workflows/deploy-staging.yml) and [`infra/aws/deploy-role.yml`](infra/aws/deploy-role.yml) implement the CI-gated Arm64 ECR build, SSM release (`HireTrack-StagingRelease`), and `rollback_sha` workflow (verified offline by `infra/aws/tests/`). Because the course AWS Free Plan account blocks IAM OIDC provider creation (`NFR-09` disposition on `#102`), staging host releases execute via the reviewed manual SSM procedure in [`docs/operations/EC2_RELEASE_RUNBOOK.md`](docs/operations/EC2_RELEASE_RUNBOOK.md) using the same pinned source SHAs and `@sha256:` image digests recorded in [`docs/operations/STAGING_DEPLOYMENT_RECORD.md`](docs/operations/STAGING_DEPLOYMENT_RECORD.md).
