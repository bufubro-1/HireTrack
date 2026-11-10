# HireTrack — Requirements Specification

**Version:** 1.1
**Date:** 10 October 2026
**Status:** Baseline — implementation-ready acceptance specification

**6 November 2026 — AWS-DOC-01 addendum:** The cloud target is AWS; service
selection remains open. See the [transition record](../architecture/AWS_TRANSITION.md).
The GCS decisions in the dated October addenda below are historical provider
choices, superseded for future deployment planning. The retained OpenAPI draft
still requires GCS-specific upload headers and generation verification; its AWS
adaptation and related security/client tests remain separate work. The existing
upload/authorization/privacy requirements still apply. No AWS implementation,
new owner approval or change to the historical test table is claimed.

## 1. Purpose and product boundary

HireTrack is an AI-assisted applicant tracking system for job requisitions, candidate applications, interview feedback, and a controlled recruitment pipeline. AI may produce structured resume information and job-fit assessments, but these are advisory only. An AI service must never autonomously reject an applicant, issue an offer, or make a hiring decision.

The scope is constrained by the [Project Charter](../CMPE331/CHARTER.md). Live-video interviews, payroll/onboarding, SaaS billing, and autonomous hiring decisions are out of scope.

## 2. Stakeholders

| Stakeholder | Primary need |
|---|---|
| Candidate | Secure application to a published job and understandable status information |
| Recruiter | Job, candidate, pipeline, and AI-assisted assessment management |
| Hiring Manager | Review authorised candidate and scorecard evidence |
| Interviewer | Submit structured feedback only for assigned candidates |
| Administrator | Manage users/roles with auditable operational access |
| QA and engineering | Testable, traceable acceptance criteria |

## 3. Functional requirements summary

| Area | Requirements | Required behaviour |
|---|---|---|
| Requisitions | FR-01, FR-02 | Recruiters create, update, publish, and close jobs while preserving qualifications. |
| Applications/resumes | FR-03–FR-05 | Candidates apply to published jobs; only validated PDFs are accepted; processing failure preserves the application. |
| AI assessment | FR-06–FR-08 | The system produces structured profiles, fit/gaps, and uncertainty; results are clearly advisory. |
| Pipeline | FR-09–FR-11 | A human actor initiates permitted state transitions; listing respects filters and authorisation. |
| Interviewing | FR-12–FR-14 | Assigned interviewers submit scorecards that authorised reviewers can inspect. |
| Notifications/audit | FR-15, FR-18 | State changes create candidate-safe notification events and human/AI action traces. |
| Authentication/roles | FR-16, FR-17 | JWT/RBAC protects operations and administrators manage role assignments. |

The complete numbered baseline is [Requirements Definition Report](../REQUIREMENTS.md).

## 4. Business rules and non-functional requirements

1. A successful application begins in `Applied`.
2. An invalid pipeline transition returns `422`; `Offer` and `Rejected` require an authorised human identity.
3. Resume/AI processing failure does not delete an application or prior human evaluation; it remains visible and auditable.
4. Candidate data, resumes, passwords, JWTs, provider keys, and raw AI prompts are not committed. Tests use synthetic data.
5. Protected inputs are schema-validated; unauthenticated requests return `401` and insufficient permission returns `403`.
6. AI output has advisory labelling and uncertainty/anomaly information.

These rules operationalise NFR-02 through NFR-07 for validation, RBAC, privacy, recoverability, and automated quality evidence.

## 5. Use-case and WBS artefacts

The [use case definitions](../requirements/USE_CASES.md) specify actors, preconditions, main/alternate flows, and acceptance criteria. The [PlantUML use-case diagram](../requirements/USE_CASE_DIAGRAM.puml) gives an actor-to-capability overview. The [WBS diagram](WBS.md) connects requirements work with design, implementation, QA, and release work packages.

## 6. Requirements-to-test traceability

| Type | Requirement/use case | Automated test | Initial status |
|---|---|---|---|
| Functional | UC-01 / FR-01, FR-02 | [test_uc01_requisitions.py](../../backend/tests/requirements/test_uc01_requisitions.py) | Failing: requisition API/RBAC not implemented |
| Functional | UC-02 / FR-03–FR-05 | [test_uc02_applications.py](../../backend/tests/requirements/test_uc02_applications.py) | Failing: application/upload API not implemented |
| Functional | UC-03 / FR-06–FR-08 | [test_uc03_assessments.py](../../backend/tests/requirements/test_uc03_assessments.py) | Failing: assessment API not implemented |
| Functional | UC-04 / FR-09, FR-10 | [test_uc04_pipeline.py](../../backend/tests/requirements/test_uc04_pipeline.py) | Failing: workflow/RBAC not implemented |
| Functional | UC-05 / FR-12–FR-14 | [test_uc05_scorecards.py](../../backend/tests/requirements/test_uc05_scorecards.py) | Failing: assignment/scorecard API not implemented |
| Functional | UC-06 / FR-11, FR-16 | [test_uc06_application_filters.py](../../backend/tests/requirements/test_uc06_application_filters.py) | Failing: application listing/RBAC not implemented |
| Functional | UC-07 / FR-17, FR-18 | [test_uc07_administration.py](../../backend/tests/requirements/test_uc07_administration.py) | Failing: administration/audit API not implemented |
| Functional | UC-08 / FR-15, FR-18 | [test_uc08_notifications.py](../../backend/tests/requirements/test_uc08_notifications.py) | Failing: notification event API not implemented |
| NFR | NFR-02 validation | [test_nfr02_input_validation.py](../../backend/tests/requirements/test_nfr02_input_validation.py) | Failing: validation endpoint not implemented |
| NFR | NFR-03 authentication/RBAC | [test_nfr03_authentication.py](../../backend/tests/requirements/test_nfr03_authentication.py) | Failing: authentication endpoint not implemented |
| NFR | NFR-06 recoverable processing failure | [test_nfr06_processing_resilience.py](../../backend/tests/requirements/test_nfr06_processing_resilience.py) | Failing: processing/audit API not implemented |

The initial failures are intentional: each test is executable acceptance criteria for behaviour not yet implemented. Existing health tests remain independent regression checks.

## 7. Open decisions

| Topic | Decision status | Owner |
|---|---|---|
| PDF limit and retention period | To be defined during design | Backend/AI/DevOps |
| AI provider/model and numeric fit score | Adapter-based decision | AI Pipeline |
| Notification provider and retry policy | To be defined during workflow design | Workflow/DevOps |
| Numeric performance threshold | To be defined before k6 quality gate | QA/DevOps |

No open decision may weaken human control, RBAC, auditability, or data minimisation.

**14 October design addendum:** Efe selected recruiter or relevant hiring manager
as the only pipeline transition actors; administrator and AI service identities
cannot transition. Initial upload requires an application-scoped secret; later
own-status read requires an emailed one-time code and a scoped candidate token.
GCS is the object store. These are design-contract decisions recorded in the
[week-two decision log](../reports/efe/WEEK_02_EFE.md); Oğuzhan and Emirhan reviews remain
open. PDF numeric limits, AI data/audit details, embedding, and candidate AI
assessment visibility require Kaan's decision. The original v1.1 test status
table above remains historical and does not evidence implementation.

**16 October design addendum:** Kaan's [PR #7](https://github.com/bufubro-1/HireTrack/pull/7)
records the 5 MB PDF limit, candidate exclusion from AI assessments,
stage-attempt processing, advisory criterion-based scoring, AI audit fields,
and synthetic-only Gemini API choice. Efe selected an embedded profile in the
same assessment run and a post-GCS completion endpoint that verifies actual
bytes before starting extraction. The current requirements, UC-02/UC-03,
analysis, and OpenAPI draft carry these contract changes. The v1.1 initial
failing-test table remains historical; Umut must extend executable acceptance
tests for candidate denial, post-upload byte validation, idempotent completion,
uncertain output, and audit fields. No feature or test pass is claimed here.

## 8. Approval criterion

This specification is accepted when every use case and testable NFR has an executable, traceable test and future implementation changes update the use case, test, and report in the same pull request.
