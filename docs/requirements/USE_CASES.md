# HireTrack — Use Case Definitions

**Version:** 1.1
**Status:** Requirements baseline
**Source:** [Requirements Definition Report](../REQUIREMENTS.md)
**Diagram:** [Use-case diagram](USE_CASE_DIAGRAM.puml)

**6 November 2026 — AWS-DOC-01:** The target cloud is AWS, with individual
services open. UC-02 below retains the GCS-specific upload draft until a
reviewed AWS contract replaces it; it must not be implemented by renaming GCS
headers. The [transition record](../architecture/AWS_TRANSITION.md) requires
create-only upload, verified byte identity, scoped grants and idempotent
completion to survive that adaptation. Use-case IDs and human decision
boundaries are unchanged; no working AWS upload is claimed.

**8 November 2026 — W5-E01–04:** The local UC-02 implementation and candidate
S3 contract now use the provider-independent flow below. Production policy,
bucket controls, SDK/runtime wiring and live acceptance remain open.
See the [W5 evidence and gates](../reports/efe/WEEK_05_REPORT.md).

AI output is advisory only. No use case allows an AI service to reject an applicant, issue an offer, or make a hiring decision without an authorised human actor.

## UC-01 — Create and publish a job requisition

| Field | Definition |
|---|---|
| Primary actor | Recruiter |
| Goal | Create and publish a job with validated qualifications |
| Requirements | FR-01, FR-02, FR-16, FR-18 |
| Preconditions | The actor is authenticated and has the `recruiter` role. |

**Main flow:** The recruiter submits the title, description, location, employment details, and required/preferred qualifications. The system validates and saves a draft. The recruiter publishes it; the system makes it public and creates audit records.

**Alternates:** Missing/invalid fields return `422`; an unauthenticated request returns `401`; insufficient role returns `403`.

**Acceptance criteria:** A published job is returned by the published-jobs API; its qualifications are retained and creation/publication are auditable.

## UC-02 — Submit an application and PDF resume

| Field | Definition |
|---|---|
| Primary actor | Candidate |
| Goal | Apply to a published job with a valid PDF resume |
| Requirements | FR-03, FR-04, FR-05, FR-18 |
| Preconditions | The target job is published. |

**Main flow:** The candidate submits contact details and a job ID. The system creates an application in `Applied` and returns an application-scoped upload secret only in that response. The candidate presents it with PDF metadata (including SHA-256) to request a private object upload target and a short-lived completion token. After direct upload, the candidate calls completion. The backend reads an exact object version and checks actual size (at most 5 MB), MIME type, `%PDF-` signature and SHA-256. Only then does it atomically link metadata and persist one extraction job. A separately reviewed worker claims that durable job. Upload and completion secrets are stored only as hashes and never logged.

**Alternates:** An unpublished job returns `404`; a non-PDF, oversized file, or post-upload byte/checksum mismatch returns `422` and no extraction starts. Missing/expired upload or completion secret returns `401`, and a valid secret for another application returns `404`. Repeated completion for the same verified object does not start another run. Text-extraction failure preserves the application and records a visible anomaly. The first 10 pages and at most approximately 30,000 extracted characters are processed; truncation is shown as `uncertain` with `PDF_TEXT_TRUNCATED`, subject to Kaan's prototype check.

**Acceptance criteria:** Application ID alone cannot initiate or complete upload; the backend validates actual stored bytes before linking a PDF, and completion creates at most one logical extraction run. Expired worker leases can retry computation under the same run; obsolete workers cannot commit results. The initial state is `Applied`, and processing failure never deletes the application. Later own-status read requires a code sent to the application's email and a scoped candidate token; that subsequent feature never exposes an AI assessment (Kaan W2-D04a).

## UC-03 — View an AI-assisted assessment

| Field | Definition |
|---|---|
| Primary actor | Recruiter |
| Goal | Review an advisory qualification assessment and uncertainty |
| Requirements | FR-06, FR-07, FR-08, FR-18, NFR-06 |
| Preconditions | The application has a resume-processing record. |

**Main flow:** For an authorized internal reader, the system returns the structured profile, per-qualification results, a code-computed advisory `fit_rating` where evidence permits, qualification gaps, processing stage summaries, and uncertainty/anomaly information. It labels the result `AI-assisted — advisory only` and records `ai.assessment.viewed` with the human actor; candidates have no access to this operation.

**Alternates:** Incomplete processing returns `pending` or `processing`; failed processing returns `failed` with an anomaly. A low-confidence result is marked `uncertain`. A missing candidate profile or all-unknown criteria never produce a fabricated score. An AI response cannot start a pipeline change.

**Acceptance criteria:** The result includes advisory labelling, application/job links, criterion evidence references, gaps, stage status, and uncertainty without retaining raw prompts or credentials. Access is RBAC-scoped and audited; the candidate own-status response contains none of these AI fields.

## UC-04 — Perform a human-controlled pipeline transition

| Field | Definition |
|---|---|
| Primary actor | Recruiter or Hiring Manager |
| Goal | Move an application through an allowed pipeline transition |
| Requirements | FR-09, FR-10, FR-11, FR-15, FR-18 |
| Preconditions | The actor is authenticated and the application exists. |

**Main flow:** A recruiter or hiring manager explicitly responsible for the application's job submits a target state, expected state/revision, operation identifier and optional reason. The system validates current authority, conditionally changes state and atomically records replay metadata and safe audit/notification intents. The private human reason is retained only in the decision record, not the audit or notification payload.

**Alternates:** An invalid transition returns `422`; an administrator, unrelated hiring manager, or AI identity attempting any pipeline transition receives `403` (or `404` to hide an out-of-scope application).

**Acceptance criteria:** Only a recruiter or explicitly responsible job manager can transition, including offer/reject. All six permitted and nineteen denied pairs are verified. A stale request returns `409`; identical authorized replay returns its recorded outcome without new effects. Notifications expose no confidential AI rationale. The accepted SDD-D01 decision resolves the authority rule; Oğuzhan has no DEL-04 delivery/review responsibility. Independent acceptance remains with Umut.

## UC-05 — Assign an interviewer and submit a scorecard

| Field | Definition |
|---|---|
| Primary actors | Recruiter (assignment), Interviewer (scorecard) |
| Goal | Collect structured technical-interview evidence |
| Requirements | FR-12, FR-13, FR-14, FR-16, FR-18 |
| Preconditions | The application is in `Technical Interview`. |

**Main flow:** The recruiter assigns one or more interviewers. An assigned interviewer submits ratings and written feedback. The system validates and links the scorecard to the application/interviewer, audits it, and makes it available to authorised recruiters and hiring managers.

**Alternates:** An unassigned interviewer receives `403`; missing ratings or feedback returns `422`.

**Acceptance criteria:** Only an assigned interviewer can submit; reviewers see the interviewer, time, ratings, and feedback.

**12 November 2026 — DEL-04 / accepted SDD-D01:** This supersedes the
8 November proposal below for new writes. Recruiters alone assign/revoke
interviewers and reopen scorecards. An assigned interviewer creates/edits a
draft, then submits four fixed criteria (`technical_knowledge`, `problem_solving`,
`solution_reasoning`, `technical_communication`), each with a strict integer
rating 1–5 and nonblank justification. Submissions are immutable; reopening
creates a linked new draft while retaining all earlier submissions. Every
request checks current identity, role, assignment, resource and revision.
Legacy two-rating submissions remain explicitly read-only; recruiter reopening
starts a blank four-criterion draft rather than inventing converted values.
Scorecards never change pipeline state or create candidate notifications.
Implementation and developer-test evidence are separate from independent QA
and live acceptance; see [DEL-04 handoff](../reports/efe/DEL04_IMPLEMENTATION_HANDOFF.md).

**8 November implementation proposal (WF-API-01):** At the user's request,
`technical_score` and `communication_score` are strict integers 1–5 and
`feedback` is required (1–2000 characters). Each assigned interviewer has
one immutable submission; a second submission returns `409`. Submission
requires `Technical Interview` and never changes the pipeline state.
Assignment management remains a separate owner-review item.

## UC-06 — Filter applications within an authorised scope

| Field | Definition |
|---|---|
| Primary actor | Recruiter or Hiring Manager |
| Goal | Find authorised applications by job and/or pipeline state |
| Requirements | FR-11, FR-16, NFR-02, NFR-04 |
| Preconditions | The actor has a valid JWT. |

**Main flow:** The actor submits job/state filters. The system applies the actor's authorisation scope and returns matching applications with the applied filters.

**Alternates:** Missing/invalid credentials return `401`; invalid filter values return `422`; inaccessible data is denied or omitted.

**Acceptance criteria:** Results respect role scope and do not expose candidate data to unauthorised users.

## UC-07 — Administer users and role assignments

| Field | Definition |
|---|---|
| Primary actor | Administrator |
| Goal | Create/manage internal users and assign roles |
| Requirements | FR-16, FR-17, FR-18 |
| Preconditions | The actor has the `administrator` role. |

**Main flow:** The administrator selects an internal user and role assignment. The system validates the request, persists the change, and creates an audit record containing actor, action, affected user, and timestamp.

**Alternates:** A non-administrator receives `403`; a missing user/role returns `404`; invalid input returns `422`.

**Acceptance criteria:** Only administrators can change roles, and every role change is auditable.

## UC-08 — Send a status-change notification

| Field | Definition |
|---|---|
| Primary actor | System, initiated by an authorised human transition |
| Goal | Notify a candidate of a relevant application-state change |
| Requirements | FR-15, FR-18 |
| Preconditions | An auditable human pipeline transition has succeeded. |

**Main flow:** The system creates a notification event with recipient, transition, delivery status, and timestamp, then dispatches the candidate-safe message through the configured provider.

**Alternates:** Provider failure retains a failed/retryable delivery status and does not reverse the completed transition.

**Acceptance criteria:** The event is traceable and never includes prompts, raw AI output, or internal scoring rationale.

## Traceability summary

| Use case | Acceptance test |
|---|---|
| UC-01 | `test_uc01_requisitions.py` |
| UC-02 | `test_uc02_applications.py` |
| UC-03 | `test_uc03_assessments.py` |
| UC-04 | `test_uc04_pipeline.py` |
| UC-05 | `test_uc05_scorecards.py` |
| UC-06 | `test_uc06_application_filters.py` |
| UC-07 | `test_uc07_administration.py` |
| UC-08 | `test_uc08_notifications.py` |
