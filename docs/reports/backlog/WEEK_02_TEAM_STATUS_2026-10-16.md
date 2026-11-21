# HireTrack — Week 2 Team Status and Continuation Plan

**Assessment date:** October 16, 2026
**Period:** October 12–18, 2026
**Reviewed sources:** `origin/main` (`ef9fa6c`), open feature branches,
[personnel plan](../PERSONEL_PLAN.md), individual Week 2 records, and GCP
setup evidence.
**Scope boundary:** This record summarizes work verifiable through commits and
documents in the repository. Statuses in GitHub Project, external PR reviews,
and unexecuted tests are not counted as completed.

## Executive Summary

- Week 2 document outputs for analysis, workflow, AI decisions, and QA
  traceability have been merged into `main`. These do not mean implementation is
  complete.
- Barkın's mockup package covering interviewer and AI assessment screens is
  ready on `origin/barkin_feat`; it has not yet been merged into `main` and
  awaits team review.
- The backend exposes only health endpoints. QA's 40 BDD scenarios are pending
  due to implementation dependencies; the relevant endpoints must be implemented
  before this state is classified as a defect.
- DevOps baseline infrastructure is set up: GCP APIs, Artifact Registry, GCS
  bucket, least-privilege runtime identity, and Firebase project. Atlas, Secret
  Manager values, Cloud Run service, and CI/CD federation are not yet set up.
- The critical path remains `A → B → C → D → E → G → H`. To proceed into Week 3,
  individual design decisions must be aligned with each other and implementation
  contracts must be frozen.

## Individual Status

| Owner | This Week's Goal | Observed Evidence | Status | Next Concrete Task |
|---|---|---|---|---|
| **Efe** | Risk register, MongoDB design, permission matrix, and requirement baseline approval | [WEEK_02_EFE.md](efe/WEEK_02_EFE.md), `888a6ea`, `4cf17a7`, `72c48e3`, `996d3fc`; analysis/OpenAPI updates on `main` | **Document/decision output accepted.** Atlas or backend implementation is not done. | Advance the FastAPI skeleton with the MongoDB contract in Week 3; link shared review notes for W2-D01/D02/D03. |
| **Oğuzhan** | Pipeline transitions, scorecard assignment, and notification events | [WEEK_02_WORKFLOW.md](oguzhan/WEEK_02_WORKFLOW.md), [WEEK_01_SCOPE.md](oguzhan/WEEK_01_SCOPE.md), `02ce3fd` | **Draft ready for review.** The document's own acceptance table shows Efe/QA review, provider/retry decision, and Project link as open. | Review W2-D01 scope with Efe, BDD scenarios with Umut, and notification retry/retention boundaries with Emirhan. |
| **Barkın** | Translate candidate, recruiter, and interviewer screen flows into designs | [FRONTEND_USER_FLOWS.md](../frontend/FRONTEND_USER_FLOWS.md) on `main`; `140a802`, `97d7fe4`, and `docs/analysis/frontend/MOCKUP_BRIEF.md` on `origin/barkin_feat` | **Mockup package ready, awaiting merge/review.** Branch evidence from October 13 reports test/lint/build PASS; this report is not re-run evidence. | Submit mockup PR for team review; bind scorecard, transition, and upload screens to the contract after Oğuzhan/Efe decisions. |
| **Kaan** | Profile/assessment schema, embedding approach, and AI decisions | [WEEK_02_DECISIONS.md](kaan/WEEK_02_DECISIONS.md), [PROFILE_ASSESSMENT_SCHEMA.md](../ai/PROFILE_ASSESSMENT_SCHEMA.md), `315343f`–`1ff0389` | **Decisions recorded on `main`.** PyMuPDF, adapter, masking, and retry implementation do not exist yet. MVP is designed for the Gemini free tier with synthetic data only. | Build the provider adapter/PyMuPDF prototype with synthetic TR/EN CVs in Week 3; keep the real-data gate closed. |
| **Umut** | BDD scenarios and traceability for critical journeys | [WeekTwoTraceability.md](umut/WeekTwoTraceability.md), BDD feature files, `4455f14` | **Scenarios and traceability present.** 1 health scenario PASS, unauthorized requisition scenario FAIL due to missing endpoint, 40 scenarios PENDING. | Add step definitions/fixtures as endpoints arrive; report known missing endpoints separately from actual regressions. |
| **Emirhan** | GCP architecture, Project/backlog, security, and quality plan | [EMIRHAN_CLOUD_ARCHITECTURE.md](emirhan/EMIRHAN_CLOUD_ARCHITECTURE.md), [EMIRHAN_CI_QUALITY_PLAN.md](emirhan/EMIRHAN_CI_QUALITY_PLAN.md), [EMIRHAN_WEEK_02.md](emirhan/EMIRHAN_WEEK_02.md), [Project #2](https://github.com/users/bufubro-1/projects/2) | **GCP baseline resources and Project/backlog import complete.** Cloud Run service, secret values, Atlas, and CI deploy identity are pending. | Add per-secret Secret Manager access once the secret/Atlas contract is ready; set up OIDC and GitHub Actions in Week 3. |

## DevOps and GCP Evidence

The setup was performed in the **HireTrack Staging** project (`hiretrack-staging`)
under the `hiretrack.bilgi@gmail.com` account. The following resources exist and
represent the configuration as of the date of this report:

| Area | Verified Status | Intentionally Omitted / Open Work |
|---|---|---|
| Cost | Free Trial billing linked; monthly ₺500 budget alert monitors only the staging project. | Services do not stop automatically when credit runs out; a budget alert is not a hard spending cap. |
| APIs | Cloud Run Admin, Artifact Registry, Cloud Build, Secret Manager, Cloud Storage, and IAM Service Account Credentials API enabled. | Additional APIs will be evaluated separately as needed. |
| Container registry | `europe-west3` / Docker / Standard Artifact Registry repository: `hiretrack`. | No image has been pushed yet. |
| File storage | Private resume bucket created in the Frankfurt region; Uniform access and Public Access Prevention enabled. | Bucket name, retention/deletion period, and signed URL TTL will be recorded with the R-02/R-06 decision. |
| Runtime identity | `hiretrack-api-staging@hiretrack-staging.iam.gserviceaccount.com`; `Storage Object User` on the bucket only. | Project-wide Owner/Editor roles and service-account JSON keys were not granted. |
| Frontend hosting | Firebase linked to the existing `hiretrack-staging` GCP project; Analytics disabled. | Firebase Hosting deploy, web app registration, and Firebase data products have not been initialized. |
| Cloud Run readiness | [backend/Dockerfile](../../backend/Dockerfile) includes a non-root Python 3.12 image and `PORT` contract; local `/v1/health` check and `tests/test_health.py` yielded **2 PASS**. | Cloud Run service, Secret Manager versions, Atlas access, and live health acceptance are pending. |

## Open Dependencies and Blockers

| ID | Impact | Owners | Closure Criterion |
|---|---|---|---|
| DEP-01 | Live Cloud Run service cannot be deployed. | Efe, Emirhan | Atlas URI/database decision, network access method, `MONGODB_URI` secret, and `/v1/health = ok/connected` evidence. |
| DEP-02 | Live upload flow is closed. | Efe, Kaan, Emirhan | R-01 PDF limit, R-02 retention/deletion, signed URL TTL, and finalization contract/test. |
| DEP-03 | Live frontend integration is closed. | Efe, Barkın, Emirhan | Auth, requisition/application endpoints, and Firebase Hosting deploy configuration. |
| DEP-04 | BDD/CI gates are not enforced yet. | Umut, Efe, Emirhan | Implemented endpoints, deterministic test fixtures, Python version pinning, and GitHub Actions workflow. |

## Process Continuation

1. **This weekend:** Barkın's mockup, Oğuzhan's workflow draft, and Kaan's AI
   decisions are reviewed by the team. Accepted decisions are linked to
   requirements, OpenAPI, and BDD traceability; unaccepted drafts are not
   implemented.
2. **Week 3:** Efe develops the FastAPI/Mongo foundation; Barkın develops shared
   Vite components; Kaan develops the adapter and PDF prototype; Umut develops
   executable test fixtures; Emirhan develops GitHub Actions, OIDC, and staging
   secret design on their respective branches.
3. **Contract gate:** Every change to auth, application/upload, AI processing,
   and workflow endpoints is reviewed together with OpenAPI, BDD, and frontend
   dependencies. AI provides recommendations only; an authorized human initiates
   Offer/Rejected transitions.
4. **Staging gate:** Once MongoDB Atlas and secrets are ready, the image is
   pushed to Artifact Registry, a Cloud Run revision is created, and the
   `ok/connected` result of `/v1/health` is verified. Firebase Hosting
   previews/deploys the frontend from the same commit; it is explicitly stated
   that mock mode is not live product evidence.
5. **Weeks 7–8:** BDD, security checks, SonarCloud, and k6 are executed on
   implemented end-to-end flows. The previous Cloud Run revision and Firebase
   release are retained as the rollback record.

## Independent Action Taken with This Report

Before preparing the report, `emirhan_feat` was 17 commits behind `origin/main`.
`origin/main` (`ef9fa6c`) was merged into this branch to align team contracts,
AI decisions, workflow documents, and QA scenarios with the DevOps work. This
merge does not alter anyone else's review/delivery status.
