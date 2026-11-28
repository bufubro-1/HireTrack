# Frontend — FastAPI Integration Guide

This guide describes how to connect the React/Vite client to the HireTrack FastAPI
backend securely and consistently. The frontend **never connects directly to
MongoDB Atlas**; all data access goes through FastAPI endpoints.

**6 November 2026 — AWS-DOC-01:** The current cloud target is AWS; frontend/API
hosting services and origins have not yet been selected. The [transition record](../architecture/AWS_TRANSITION.md)
is the primary source. In the future, HTTPS, SPA deep-link routing, and explicit CORS
origins will be verified against the same source commit. The selected API address is entered
into the `VITE_API_BASE_URL` build setting; AWS keys or server secrets are never placed in
`VITE_*` fields. Local development steps remain unchanged; there is no live AWS acceptance yet.

**28 November 2026 — Current staging & merge update:** The 6 November and 8 November notices in this guide are preserved as historical snapshots. Staging runs on EC2 + Caddy in `eu-north-1` with same-origin `/v1` routing (see [`STAGING_DEPLOYMENT_RECORD.md`](../operations/STAGING_DEPLOYMENT_RECORD.md) and [`WEEK_08_REPORT.md`](../reports/emirhan/WEEK_08_REPORT.md)), and all live frontend routes are merged on `main` (see [`frontend/README.md`](../../frontend/README.md)).

```text
React / Vite → Axios → FastAPI (http://localhost:8000/v1) → MongoDB Atlas
```

## 1. Starting the Backend

With a local `backend/.env` file containing the Atlas URI, the backend owner runs
the following command:

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

To verify a successful connection:

```bash
curl http://localhost:8000/v1/health
```

Expected response:

```json
{
  "status": "ok",
  "database": {
    "status": "connected"
  }
}
```

A `degraded` status indicates that the backend is reachable, but the Atlas URI is
missing or the database cannot be reached. The URI, password, and Atlas connection
details are never exposed to the frontend.

## 2. Vite Environment Variable

Create `.env.local` in the frontend project:

```env
VITE_API_BASE_URL=http://localhost:8000/v1
```

Vite exposes only variables prefixed with `VITE_` to the client. Therefore, never put
the MongoDB URI, Atlas database user password, JWT signing key, or any other secret value
in this file. `.env.local` is not added to source control.

## 3. Axios Client

Recommended file: `src/lib/api.ts`.

```ts
import axios from "axios";
import { useAuth } from "../auth";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const session = useAuth.getState().session;

  if (session?.token && !session.demo && Date.now() < session.expiresAt) {
    config.headers.Authorization = `Bearer ${session.token}`;
  }

  return config;
});
```

A JWT is stored in the in-memory session only when `/auth/login` succeeds; if there
is no token, the `Authorization` header is not sent. Never store the token in persistent
browser storage, logs, or error messages. Candidate access and upload tokens are kept
separate from this internal user JWT interceptor.

## 4. Initial Connection Test

Example React component:

```tsx
import { useEffect, useState } from "react";
import { api } from "./lib/api";

type Health = {
  status: "ok" | "degraded";
  database: { status: "connected" | "not_configured" | "unavailable" };
};

export function ApiStatus() {
  const [health, setHealth] = useState<Health | null>(null);

  useEffect(() => {
    api.get<Health>("/health")
      .then(({ data }) => setHealth(data))
      .catch(() => setHealth({ status: "degraded", database: { status: "unavailable" } }));
  }, []);

  return <p>API: {health?.status ?? "kontrol ediliyor"}</p>;
}
```

In the browser network tab, verify that the request URL is
`http://localhost:8000/v1/health` and the response is `200` with `status: "ok"`.

## 5. CORS

By default, the backend allows the Vite development server:

```text
http://localhost:5173
```

If the frontend runs on a different port, add it as a comma-separated value to
`CORS_ORIGINS` in the backend's `backend/.env` file:

```env
CORS_ORIGINS=http://localhost:5173,http://localhost:4173
```

CORS changes do not take effect until the backend is restarted. Do not use `*` for
development; especially for requests using JWTs, only trusted origins are configured.

## 6. Contract and Error Behavior

The machine-readable API contract is in [api/openapi.yaml](../../api/openapi.yaml).
The frontend must implement endpoints, request bodies, and response types from this file.

| HTTP code | Frontend behavior |
|---|---|
| `200` / `201` | Display the successful result on screen. |
| `202` | Upload verified and processing accepted; do not assume the AI result is ready. |
| `401` | Session is invalid; clear the token and redirect to the login screen. |
| `403` | Unauthorized; display an access denied message. |
| `404` | Display a resource not found message. |
| `422` | Display user-correctable field validation errors. |
| `5xx` / network error | Display a generic error and retry option; do not expose internal technical details. |

In the live PDF upload flow, the client computes the file's SHA-256 digest, checks the
5 MB (5,000,000 bytes in the API draft) limit, and sends a PUT request to the object store
using the signed URL and **all** `upload_headers` values from the upload initiation
response. Next, it calls the completion endpoint with `X-Upload-Completion-Token`.
Extraction does not start until the backend verifies the actual object version's bytes;
the `202` returned to the client indicates only accepted processing status. The upload secret,
completion token, and signed URL are never written to persistent storage or logs.
`candidate-view` shows only application status; the AI assessment belongs to the authorized
internal user screen.

**8 November 2026 — W5-E01–04:** Local API and AWS-02 S3 adapter draft were added.
The S3 draft signs `Content-Type`, `If-None-Match: *`, and Base64
`x-amz-checksum-sha256` headers. The client forwards them unmodified;
the hex SHA-256 in the checksum input and the Base64 value in the signed header do not
use the same encoding. API CORS allows both upload credential headers;
S3 bucket CORS and API Gateway settings will be verified separately.

The `processing_status` field of a completion `202` response may also be
`completed`, `uncertain`, or `failed` on repeated calls; the same job is not
restarted. On an upload failure, the existing application is preserved; after `401` or `422`,
a new upload intent is requested. `409` indicates an already accepted resume or concurrent
modification, and `429` indicates the configured attempt limit. The application is not recreated.
If the signed PUT returns `403`, the target can be refreshed. If a previous PUT response was
lost and a retry returns `412`, the client proceeds to completion; the existing
object is accepted only if the backend's version and byte verification succeeds.

`frontend/src/applications.ts` was adapted to this contract based on Barkın's previously
merged `d238d28` client. *(Historical 8 November W5 snapshot: at the time this note was written, the candidate form on that branch still used the demo flow pending merge with Barkın's W5 UI branch; live candidate intake and browser tests are now merged on `main`.)*
Staff application reads return a safe `processing_status` and, if present,
`processing_anomaly_code`; they never return tokens or object keys.

**Live launch gate:** Efe/Emirhan verify security TTLs, retention, and actual
SDK/runtime composition; Kaan verifies job execution/recovery; Barkın/Umut verify live
header/CORS/retry flows. Until these decisions and staging evidence arrive, the default
backend returns `503` for upload. The client never receives AWS credentials.

## 7. Human Control Rule

The AI result returned by the assessment endpoint is advisory. The frontend must label
the assessment as "AI-assisted" and make any uncertainty or anomaly information visible.
`Offer` and `Rejected` pipeline transitions can only be initiated by an authorized,
logged-in human user. No UI flow may perform automatic transitions or automatic decisions
based on AI output.

## Connection Checklist

- [ ] Backend returns `status: "ok"` on `GET /v1/health`.
- [ ] Frontend `.env.local` contains only `VITE_API_BASE_URL`.
- [ ] Vite URL ends with `/v1`.
- [ ] Browser requests produce no CORS errors.
- [ ] No Atlas URI, database user password, or JWT key exists in frontend code
      or in Git.

## DEL-04 contract handoff — 12 November 2026

Tracking: #87/#88 backend; Barkın owns #93/#94 UI; Umut owns independent
#105/#106 acceptance. Oğuzhan has no responsibility or dependency.
The [OpenAPI contract](../../api/openapi.yaml) defines the new mandatory write
payloads. This section describes backend behavior, not completed UI integration.

- All workflow mutations require a UUID `operation_id` and strict integer
  `expected_revision`. Applications and scorecard-list envelopes expose
  `workflow_revision`; assignment GET responses expose the owning document's
  revision. A job has its own revision independent of application revisions.
- A transition additionally requires `expected_state` and `target_state`.
  Retry an uncertain outcome with the **same identifier and identical body**.
  Authorized replay returns the original state/revision; other Application
  fields are read from the current record. Refresh the application before a
  new action. A different actor/body reusing the identifier receives `409`.
- On `409`, reload current state/version before creating a new operation.
  A lost response or `503` may be retried identically. A new operation identifier
  is not a safe substitute for reconciling an uncertain prior outcome.
  Invalid transition pairs return `422`; removed authority remains `403/404`,
  even when replaying a formerly successful request.
- Recruiter-only GET/PUT `/requisitions/{id}/responsible-managers` reads/replaces
  `manager_ids`. Only active human hiring managers are assignable. Responsibility
  controls manager transitions but does not broaden their organization-wide reads;
  old application-local `transition_manager_ids` grants no authority.
- Recruiter-only GET/PUT `/applications/{id}/interviewers` reads/replaces
  `interviewer_ids`. PUT requires Technical Interview; an empty list revokes
  assignments. Public job responses contain no responsibility membership.
- POST `/applications/{id}/scorecards` creates an assigned author's draft.
  PATCH `/applications/{id}/scorecards/{card_id}` replaces draft `criteria`.
  The four keys are `technical_knowledge`, `problem_solving`,
  `solution_reasoning`, `technical_communication`; values contain `rating` and
  `justification`. Draft criteria may be incomplete; omission/empty criteria
  clears the draft. Ratings, when provided, must be integers 1–5.
- POST `.../{card_id}/submit` requires all four complete criteria. POST
  `.../{card_id}/reopen` is recruiter-only and creates the next linked draft.
  Both take only operation/revision metadata. Submitted versions cannot be edited;
  the author must remain assigned. All scorecard writes require Technical Interview.
- Scorecard mutations return a stable receipt (`id`, `application_id`,
  `interviewer_id`, `version`, `status`, `previous_version_id`, `workflow_revision`),
  not feedback content. GET scorecards supplies current authorized content.
  Recruiter/manager reviewers see submissions; assigned interviewers also see
  their own drafts. Administrator reads remain audited. `format: legacy`
  records are read-only and retain the original two-rating fields; reopening
  one starts an empty version-one draft without inferred four-criterion values.

Old transition payloads and two-rating scorecard writes now return `422`.
AI assessments and scorecards remain advisory and never initiate transitions.

## DEL-05 candidate own-status handoff — 13 November 2026

Tracking: #72 backend; #95 frontend; #102 SES/security runtime; #105/#106 independent acceptance. The implementation is published in [PR #115](https://github.com/bufubro-1/HireTrack/pull/115); deployment and independent acceptance remain pending.

1. POST `/v1/candidate-access-requests` with `{application_id, email}`. Every syntactically valid matched/unmatched/throttled request receives the same empty 202; do not parse JSON or claim email delivery/existence. Candidate-access configuration/service unavailability may return sanitized 503; invalid payloads return sanitized 422.
2. POST `/v1/candidate-access-sessions` with `{application_id, code}`. Eight-digit codes expire after 600 seconds, are single-use and exhaust after five incorrect attempts. Invalid/expired/consumed/exhausted codes return the same 401. A successful exchange returns `{access_token, token_type: "bearer", expires_in: 900}`. A lost exchange response may leave the code consumed; request a fresh code rather than assuming replay returns the original token.
3. GET `/v1/applications/{application_id}/candidate-view` with `Authorization: Bearer <candidate token>`. The allowlist is `id`, `job_id`, `state`, `created_at`, optional `updated_at`. Pipeline state is public to the verified candidate; AI processing stages and all contact/resume/assessment/scorecard/audit data are excluded. Invalid/expired credentials return 401; a valid cross-application token or absent application returns 404.

All three operations use `Cache-Control: no-store`. Keep codes/tokens only in memory, separate from the staff session. Never use URLs, browser storage, logs or analytics payloads for credentials. Requesting another code does not revoke existing read sessions; new issuance supersedes the prior code. Tokens have fixed 900-second expiry and no refresh operation.

Selected rolling limits: three requests per application and normalized email per 900 seconds, 60-second issuance cooldown and twenty requests per trusted source IP per 900 seconds. Throttled requests still receive 202. The UI may display the resend timer but must not infer remaining server budget or application existence. No constant-time response guarantee is claimed.

Background delivery retains no plaintext code for restart recovery. Interrupted or uncertain sending is never automatically retried; the user can request a new code subject to the same limits. SES acceptance is not proof of mailbox receipt. Barkin owns UI behavior; Emirhan reviews runtime/proxy/SDK/secret configuration; Umut verifies the actual synthetic browser/email journey. Local captured-sender tests do not complete these gates.

Runtime/SES preparation follows the single [AWS-REGION-01 decision](../decisions.md#aws-region-01--confirmed-stockholm-staging-region): Stockholm (`eu-north-1`). This does not authorize provisioning or establish live email delivery.
