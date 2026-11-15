# HireTrack — Requirements Definition Report

**Version:** 1.0.4 (21 October 2026 integration draft; approved 1.0 baseline unchanged)

**Date:** 21 October 2026

**Status:** Efe's design decisions and Kaan's AI/PDF decisions recorded; shared API, workflow, and security reviews pending

**Source:** [Project Charter](CMPE331/CHARTER.md)

**6 November 2026 — AWS-DOC-01:** AWS replaces GCP as the target cloud;
individual services remain open. The [transition record](architecture/AWS_TRANSITION.md)
defines deployment, privacy, upload-contract and recovery gates for
FR-04/05/16/18 and NFR-04/05/06/09. Requirement IDs, product scope, MongoDB Atlas,
AI/email decisions and human-only hiring authority are unchanged. The GCS
upload draft and manual GCP workflow remain migration dependencies, not AWS
implementation evidence; historical baseline dates and approvals below stand.

The approved 1.0 baseline is preserved at commit `3ca0ed0`. This clarification
records application ownership, transition authority, and Kaan's AI/PDF decisions
from PR #7. The candidate can read only their own application status, never the
AI assessment. This draft integrates the 17 October analysis branch and Efe's
16 October API contract branch; it does not grant either branch a new owner
approval. API/data and security integration reviews remain open.

## 1. Purpose

HireTrack is an AI-assisted Applicant Tracking System (ATS) for managing job requisitions, candidate applications, assessments, and recruitment workflows. It gives recruiters structured, auditable information to support their judgement. AI output is advisory only: it must never autonomously reject a candidate, issue an offer, or make a hiring decision.

## 2. Scope

### In scope

* Job requisition creation, update, publication, and management.
* Candidate applications and PDF resume upload.
* Resume text extraction, structured profile extraction, AI-assisted matching, and gap analysis.
* A controlled applicant pipeline: `Applied`, `Screened`, `Technical Interview`, `Offer`, and `Rejected`.
* Interviewer scorecards, event-driven applicant notifications, RBAC, and auditable AI output.

### Out of scope

* Built-in live video interviewing, payroll, onboarding, employment contracts, multi-tenant billing, and autonomous hiring decisions.

## 3. Stakeholders and users

| Stakeholder or user | Need from the system |
|---|---|
| Product Owner | A demonstrable, traceable MVP aligned with the Charter. |
| Candidate | A simple application experience and clear status notifications. |
| Recruiter | Job, candidate, and workflow management with AI-supported review. |
| Hiring Manager | Visibility of shortlisted candidates and interview evidence. |
| Technical Interviewer | Assigned candidate scorecards and structured feedback. |
| System Administrator | Secure user, role, and permission administration. |
| Engineering, QA, and DevOps teams | Clear acceptance criteria, testability, and deployable services. |

## 4. Terms

| Term | Definition |
|---|---|
| Job requisition | A job opening with publication state and required qualifications. |
| Application | A candidate’s submission for one job requisition. |
| Scorecard | Structured interviewer scores and written feedback for an application. |
| AI assessment | Advisory structured output comparing an extracted candidate profile with job requirements. |
| Audit record | Immutable trace information for an AI operation or human recruitment action. |

## 5. Functional requirements

| ID | Requirement | Acceptance criteria |
|---|---|---|
| FR-01 | An authorized recruiter shall create, edit, publish, and close job requisitions. | Required job fields are validated; unauthorized requests are denied; only published jobs are publicly visible. |
| FR-02 | A job requisition shall store title, description, location, employment information, and configurable required/preferred qualifications. | A saved requisition can be retrieved with its qualification criteria intact. |
| FR-03 | A candidate shall browse published jobs and submit an application for one job requisition. | The application requires defined personal/contact fields and a selected published job. |
| FR-04 | The system shall accept a PDF resume as part of an application and validate the upload before linking it to the application or processing it. | A non-PDF or file over 5 MB is rejected with a clear validation message; the stored bytes are verified before the file is linked to the application or AI extraction begins. |
| FR-05 | The system shall extract text from an accepted PDF resume and create a processing result. | Successful extraction is associated with the application; failure preserves the application and creates a visible processing anomaly. |
| FR-06 | The AI pipeline shall derive a structured candidate profile from extracted resume text. | The result records extracted skills, experience, and education where available, plus processing metadata. |
| FR-07 | The AI pipeline shall compare the structured candidate profile with the requisition qualifications. | It returns an advisory job-fit assessment, qualification gaps, and an explainable score or rating. |
| FR-08 | A recruiter shall be able to view AI output and related anomaly or uncertainty information before making a human decision. | The UI/API labels the result as AI-assisted and shows its linked application and job. |
| FR-09 | The system shall manage an application through `Applied`, `Screened`, `Technical Interview`, `Offer`, and `Rejected`. | Invalid state changes are rejected; every permitted transition has an actor and timestamp. |
| FR-10 | Only a human user with the required role shall move an application to `Offer` or `Rejected`. | No AI process can invoke these transitions; unauthorized users receive an access-denied response. |
| FR-11 | Recruiters and hiring managers shall list and filter applications by requisition and pipeline state. | Results respect authorization scope and return the active filters. |
| FR-12 | A recruiter shall assign or revoke interviewers for an application in technical interview. | Current assignment and role are checked for every interviewer operation; only recruiters assign or reopen scorecards (accepted SDD-D01). |
| FR-13 | An assigned interviewer shall save drafts and submit a structured scorecard. | Each of technical_knowledge, problem_solving, solution_reasoning and technical_communication requires an integer 1–5 and written justification on submission; submitted versions are immutable. |
| FR-14 | Hiring managers and authorized recruiters shall review submitted scorecards. | The view identifies interviewer, submission time, criteria and version; recruiter reopening preserves the submission and creates a linked draft. |
| FR-15 | The system shall create a notification event for a relevant candidate status change. | It records recipient, triggering transition, delivery status, and timestamp without exposing AI-only internal details. |
| FR-16 | The system shall authenticate internal users and enforce RBAC for protected operations. | Missing or invalid credentials return 401; authenticated users without permission receive 403. |
| FR-17 | A system administrator shall manage internal users, roles, and role assignments. | Changes are administrator-only and audit logged. |
| FR-18 | The system shall retain an audit record for AI operations and human recruitment actions. | The record includes actor/service, action, time, related entity, relevant input/output reference, and anomaly where applicable; AI service results carry service and model/prompt/schema versions without raw personal data. |

## 6. Business rules and workflow

1. AI assessments are decision support, never an autonomous decision maker.
2. A candidate application starts in `Applied` after successful submission.
3. State transitions are explicitly initiated by an authorized recruiter or a hiring manager explicitly responsible for the application's job; `Offer` and `Rejected` require the same human authority. Administrators and AI services cannot initiate pipeline transitions. The six permitted pairs are Applied → Screened/Rejected, Screened → Technical Interview/Rejected, and Technical Interview → Offer/Rejected. All other pairs return 422; stale state/revision returns 409. Identical authorized operation replay creates no duplicate effects (accepted SDD-D01).
4. A failed PDF parse or AI operation does not delete the application, resume, or existing human evaluation.
5. An interviewer may access and submit feedback only for applications assigned to that interviewer.
6. Every state change, scorecard submission, administrative authorization change, and AI processing result is auditable.
7. Applicant notifications must not disclose confidential AI prompts, raw model output, or internal scoring rationale.

## 7. Role-permission baseline

| Capability | Candidate | Recruiter | Hiring Manager | Interviewer | Administrator |
|---|:---:|:---:|:---:|:---:|:---:|
| Browse published jobs / submit application | Yes | — | — | — | — |
| Manage job requisitions | — | Yes | Review | — | Yes |
| View candidate applications | Own only, after email verification | Yes | Single organization | Assigned only | Administrative access |
| View AI assessments | No | Yes | Single organization | Assigned only | Administrative access |
| Change pipeline state | — | Yes | Explicitly responsible job | — | — |
| Assign interviewers / reopen scorecards | — | Yes | — | — | — |
| Review submitted scorecards | — | Yes | Yes | Own versions, while assigned | Audited administrative access |
| Save and submit scorecard drafts | — | — | — | Own draft, while assigned | — |
| Manage users and roles | — | — | — | — | Yes |

## 8. Non-functional requirements

| ID | Requirement | Validation method |
|---|---|---|
| NFR-01 | The backend shall use Python and FastAPI; the web client shall use React, TypeScript, and Vite. | Architecture and code review. |
| NFR-02 | All protected API inputs shall be schema-validated and return meaningful client error responses. | Unit and integration tests. |
| NFR-03 | Authentication shall use JWT and passwords shall be stored only with a strong one-way bcrypt-compatible hash. | Security test and configuration review. |
| NFR-04 | Candidate data shall be protected in transit with TLS and in access paths with RBAC. | Deployment/configuration review and authorization tests. |
| NFR-05 | Credentials, tokens, resumes, and production candidate data shall not be committed to source control. | Repository review and secret-scanning checks. |
| NFR-06 | AI and document-processing failures shall be observable, auditable, and recoverable without losing the application. | Failure-path integration tests. |
| NFR-07 | Critical user journeys shall have automated unit, integration, and BDD coverage. | Pytest/Behave reports in CI. |
| NFR-08 | API performance shall be measured with k6 and code quality inspected with SonarCloud before MVP demonstration. | Stored k6 and SonarCloud results. |
| NFR-09 | The application shall be deployable through GitHub Actions with environment-specific secrets. | Successful staging/demo deployment. |

## 9. Traceability to Charter scope

| Charter scope item | Requirements |
|---|---|
| Job requisition management | FR-01, FR-02 |
| Candidate application and resume ingestion | FR-03–FR-05 |
| AI-assisted analysis, matching, and gap analysis | FR-06–FR-08 |
| State-driven recruitment pipeline | FR-09–FR-11 |
| Collaborative interview scorecards | FR-12–FR-14 |
| Automated applicant notifications | FR-15 |
| Role-based access control | FR-16, FR-17, NFR-03–NFR-04 |
| AI output auditing | FR-18, NFR-06 |

## 10. Open implementation parameters

Kaan set a 5 MB PDF size limit and selected the Gemini API free quota for
synthetic-only MVP work (PR #7); the exact model remains a prototype decision.
Real candidate data must not be sent to that quota. Resume/audit retention,
notification provider, and numeric performance targets remain open. Their
values must preserve the security, human-control, and auditability requirements
in this baseline.
