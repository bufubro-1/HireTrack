# HireTrack — Cloud Architecture Proposal

**Owner:** Emirhan Sandal · **Date:** 14 October 2026 · **Target:** Week 2
**Status:** Foundational staging resources were created on 16 October; live service and
secret/Atlas dependencies remain pending.

> **6 November 2026 — AWS-DOC-01 current guidance:** This document and its linked
> GCP diagram are the historical October design and setup record. The provider
> discrepancy and status statements below belong to that date; the current cloud
> target is AWS, with service selection open. New architecture options,
> IAM/network/budget decisions, and acceptance gates are documented in the
> [AWS transition record](../../architecture/AWS_TRANSITION.md). GCP resource,
> billing, and permission evidence is not assumed to be transferred to or
> verified in AWS. This note does not alter the historical report or GCP
> resources.

## Sources and decision boundaries

The [personnel plan](../../PERSONEL_PLAN.md) assigns Cloud Run, Firebase Hosting,
GCS, and Secret Manager design to Emirhan. [Requirements](../../REQUIREMENTS.md)
NFR-04, NFR-05, NFR-06, and NFR-09 define the security, recoverability, and
deployment boundaries. The [course syllabus](../../CMPE331/syllabus.md) requires
an architecture diagram and review evidence.

**Discrepancy awaiting decision (at October baseline):** [Charter section 4](../../CMPE331/CHARTER.md)
listed S3/R2 and Render/App Runner while the personnel plan selected GCP. This
document designs the weekly GCP task; a charter change is not assumed to be
approved by this proposal alone. Efe's provider decision and charter alignment
must be recorded prior to deployment.

## Components and data flow

Source diagram: [PlantUML architecture diagram](EMIRHAN_CLOUD_ARCHITECTURE.puml).

| Component | Responsibility | Stored data |
|---|---|---|
| Firebase Hosting | Serve React/Vite build over HTTPS; rewrite SPA routes to `index.html` | Static assets; no candidate data or secrets |
| Cloud Run | FastAPI `/v1` API, JWT/RBAC, upload authorization, and job state | MongoDB/GCS references rather than local persistent state |
| MongoDB Atlas | Users, job postings, applications, assessments, job state, and minimal audit logs | Structured records; not the raw PDF file itself |
| GCS | Private PDF objects | Resume files; no public buckets |
| Secret Manager | Backend connection and provider secrets | MongoDB URI; auth/AI/email secrets once implemented |
| Artifact Registry | Cloud Run container images | Image digests associated with commit SHAs |
| Cloud Logging | Operational errors and deployment observability | Request/job IDs, error codes; no CV text, tokens, or URL signatures |

Proposed flow:

1. The browser loads the UI from Firebase Hosting and makes HTTPS requests to Cloud Run.
2. The backend validates application permissions and input payloads. CORS accepts
   only the designated frontend origins; CORS is not an authorization boundary.
3. The backend generates a short-lived, method- and object-restricted signed
   upload URL for an unguessable object key bound to the application. The
   candidate uploads the PDF directly to GCS.
4. The finalization API verifies object ownership, actual uploaded byte size, PDF
   signature/content, and checksum rather than trusting client-supplied MIME
   metadata alone. Unverified files never enter AI processing.
5. PDF/AI job status and anomaly codes are persisted to MongoDB. Authorized human
   reviewers inspect the results; `Offer` and `Rejected` decisions are never
   made by AI.

Because a [GCS signed URL](https://cloud.google.com/storage/docs/access-control/signed-urls)
grants access to anyone possessing the link during its validity window, full
signed URLs are never logged. URL TTL and maximum PDF byte size depend on the
R-01/R-06 decisions.

## Environment and access design

- Development: local backend/frontend, synthetic fixtures, and mocks.
- Staging: dedicated bucket, secrets, Atlas database, and runtime service
  account. Demo environment separation is finalized during deployment week;
  production/real candidate data is never used.
- Cloud Run region, GCS location, and Atlas region are selected together; regions
  are not locked before verifying data locality, access, service availability,
  and budget.
- The runtime service account accesses only the required object operations in its
  environment bucket and the required secrets. Project-wide Owner/Editor roles
  are never granted.
- For signed URL generation, service account IAM signing is preferred over
  exported JSON key files; object permissions and `signBlob` authority on the
  signing identity are verified separately. Object deletion permission is granted
  only if required by an approved deletion/cleanup flow.
- The deployment identity is separate from the runtime identity. For GitHub
  Actions, [Workload Identity Federation](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines)
  is used with trust restricted to the repository and deployment
  branch/environment.
- Atlas connectivity uses TLS and a least-privilege database user. How Cloud Run
  egress is added to the Atlas network allowlist remains an open decision;
  `0.0.0.0/0` is not an accepted default solution.

## Secrets and frontend configuration

Current backend settings are `MONGODB_URI`, `MONGODB_DATABASE`, and
`CORS_ORIGINS`. `MONGODB_URI` is injected at runtime from Secret Manager; the
others are environment configuration variables. Per the
[Cloud Run secrets documentation](https://cloud.google.com/run/docs/configuring/services/secrets),
secrets mounted as environment variables are pinned to a specific version. New
JWT/AI/email settings are defined by contract as their corresponding code lands.

Frontend `VITE_API_BASE_URL` and `VITE_USE_MOCKS` are set at build time. No
secrets are ever placed into `VITE_*` variables. While backend business/auth
endpoints remain unimplemented, a mock-disabled UI cannot be presented as a
complete live product.

## Continuity, observability, and rollback

`BackgroundTasks` mentioned in the personnel plan is not a durable queue. Due to
Cloud Run [autoscaling](https://cloud.google.com/run/docs/about-instance-autoscaling),
instance lifecycle events can interrupt in-process background tasks. Persistent
job state, timeouts, retries, and idempotency are designed with Efe and Kaan;
setting a minimum instance count alone does not prevent job loss. Acceptance
criterion: across an instance interruption, the application must be preserved
and the job must be retryable or surface a visible error state.

Staging verification checks more than an HTTP 200 status code: the `/v1/health`
endpoint returns 200 with `degraded` when the database is unavailable. Connected
DB acceptance requires `status=ok` and `database.status=connected`. Logs are
separately verified to ensure no secrets or candidate-identifying content are
emitted. The previous Cloud Run revision and frontend release are recorded for
rollback; data migrations are evaluated separately.

## Open decisions and acceptance

| Topic | Owner | Required record |
|---|---|---|
| GCP alignment with Charter | Efe / Emirhan | Provider decision and document update |
| GCP access, project ID, billing, and budget | Emirhan | `hiretrack-staging`, Free Trial billing, and ₺500 monthly budget alert verified |
| Region, GCS IAM, signed URL TTL (R-06) | Emirhan | Region and permission matrix; upload access test |
| PDF size and verification (R-01) | Efe / Kaan | Backend limits and tests |
| Retention/deletion (R-02) | Efe / Emirhan | GCS + MongoDB deletion and audit policy |
| Background processing and Atlas network access | Efe / Kaan / Emirhan | Interruption recovery and connectivity evidence |

Week 2 design acceptance criteria: component/flow diagram, environment and
permission boundaries, secret management plan, open decision owners, and human
review record. GCP runtime connectivity and live deployment are proven
separately; this document does not mark them complete.
