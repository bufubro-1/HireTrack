# HireTrack — Workflow Scope, Candidate States, and Event Inventory

**Task owner:** Oğuzhan Yıldırtan
**Related goal:** 5–11 October 2026, Week 1; work carried over to Week 2
**Date prepared:** 14 October 2026
**Status:** Draft — awaiting Oğuzhan's content review and team evaluation.
**Preparation support:** Codex; human review and approval record not yet added.
**Linked work:** W1-04 — RBAC and pipeline human control; individual contribution deliverable for workflow scope and event inventory.

This document addresses the open work noted in the [personnel plan](../../PERSONEL_PLAN.md) and the [Week 1 closure report](../closure/WEEK_01_CLOSURE_REPORT.md). It does not alter the historical closure outcome; it is not evidence of approval, a working feature, or a completed individual contribution.

## 1. Purpose and sources

The purpose is to define where an application sits in the hiring process, the events that occur during the process, and the responsibility boundaries across teams. AI assessment is advisory; it cannot initiate state changes and cannot make hiring, rejection, or offer decisions.

- Product boundary: [Charter, section 3](../../CMPE331/CHARTER.md).
- Behavior: [requirements, FR-03–FR-18 and sections 6–7](../../REQUIREMENTS.md); [UC-02–UC-08](../../requirements/USE_CASES.md).
- Data and authorization boundary: [analysis, sections 1–5](../../ANALYSIS.md).
- Request/response contract: [OpenAPI](../../../api/openapi.yaml).
- Course deliverable: [syllabus, Project Deliverables](../../CMPE331/syllabus.md). This output contributes to the requirements/analysis package; it does not replace the full analysis report.

## 2. Workflow scope and team boundaries

| Area | Workflow contribution | Collaborators |
|---|---|---|
| Application intake | Define the initial state and the records to preserve when errors occur | Efe; Kaan for PDF processing |
| Candidate stages | Define states, human control, and transition rule requirements | Efe for API/data, Barkın for UI screens |
| Interviewer and scorecard | Define assignment boundaries, submission restricted to the assigned interviewer, and authorized review | Efe, Barkın, Umut |
| Notification | Define triggering events, content boundaries visible to the candidate, and impact of delivery failures | Efe, Emirhan |
| Audit and acceptance | Define tracking of who performed an action, when, and for which application; define success/failure scenarios | Efe, Umut; Kaan for AI events |

Job posting management and authentication are dependencies of this workflow. Implementation ownership of the AI model, PDF extraction, database, frontend, and cloud infrastructure remains with the respective team members designated in the personnel plan. Alignment of workflow rules with those components is reviewed jointly.

Live video interviews, payroll, onboarding, contract management, compensation, and autonomous AI decisions are out of scope per the Charter.

## 3. Core concepts and candidate states

- **State:** The current hiring stage of an application.
- **Transition:** An authorization- and rule-bound change from one state to another.
- **Event:** An action that has occurred, such as application intake or scorecard submission.
- **Audit:** The trail recording the actor, timestamp, and relevant record references of an operation.
- **Scorecard:** The evaluation form containing an interviewer's ratings and written feedback.

| State | Meaning in this inventory | Strict boundary |
|---|---|---|
| `Applied` | Application successfully received | Initial state; does not wait for AI processing to finish. |
| `Screened` | Preliminary screening stage | An AI score cannot automatically trigger a transition into this state. Detailed entry criteria are a Week 2 decision. |
| `Technical Interview` | Technical interview stage | FR-12 and UC-05 associate interviewer assignment with this stage. |
| `Offer` | Stage where an authorized human records an offer decision | Cannot be initiated by AI; does not imply contract or onboarding management. |
| `Rejected` | Stage where an authorized human records a rejection decision | A low AI score or PDF error cannot be an automatic rejection reason. |

The order of the table does not define transition permissions. Rules for skipping stages, moving backward, and reopening after `Offer`/`Rejected` are not fully specified in existing sources and will be decided in Week 2.

`Application.state` and `Assessment.processing_status` are distinct fields. For example, while a synthetic application is in the `Applied` state, PDF processing may be `failed`. Processing errors must be visible and auditable, while the application and any existing human evaluations are preserved (FR-05, NFR-06).

## 4. Actors and human control

| Actor | Boundary from a workflow perspective |
|---|---|
| Candidate | Submits applications; never changes the hiring stage. Access to their own application is bounded by the email proof and application-scoped token in W2-D02; Emirhan's security review is open. |
| Recruiter | Initiates human transitions, assigns interviewers, and reviews evaluations for applications within their authorization scope. |
| Hiring Manager | Can initiate all human transitions on relevant applications (Efe W2-D01); resource-scope review is part of the Week 2 deliverable. |
| Interviewer | Accesses the scorecard and submits feedback strictly for applications assigned to them; never initiates pipeline transitions. |
| Administrator | Manages users/roles; subject to operational access boundaries and auditing on candidate data. Per Efe's W2-D01 decision, cannot initiate any pipeline transitions; a separate ambiguity regarding assignment authority is noted in the Week 2 record. |
| AI/PDF service | Produces processing results, recommendations, and anomalies; never initiates any hiring state transition. |

Missing/invalid credentials receive `401`, an authenticated but unauthorized actor receives `403`, and a rule-violating transition receives `422`. A valid human operation is tracked with actor, previous/next state, timestamp, and reason if provided. Enforcing the human/service distinction is the backend's responsibility.

## 5. Event inventory

Identifiers such as `WF-E01` are tracking IDs strictly for this analysis; they are not application event names or a new API contract. The existence of an event does not imply that an email is sent in every case.

| ID / event | Initiator or producer | Expected outcome and boundary | Source |
|---|---|---|---|
| WF-E01 — Application accepted | Backend validating candidate request | Application to a published job starts in `Applied`; application/job reference and timestamp are tracked. An application-received email is not mandated in current sources. | FR-03, FR-18; UC-02 |
| WF-E02 — PDF processing outcome produced | PDF service | Success or visible error/anomaly is recorded. Application and prior human evaluations are preserved; hiring state does not change automatically. | FR-05, FR-18, NFR-06 |
| WF-E03 — AI assessment outcome produced | AI service | Recommendation, uncertainty, or failure is displayed and audited. Does not initiate a hiring transition or candidate decision notification. Detailed AI events belong to Kaan's domain. | FR-06–FR-08, FR-18; UC-03 |
| WF-E04 — Human transition completed | Backend accepting authorized human request | Previous/next state, actor, timestamp, and provided reason are audited. A notification event is created for relevant transitions; which transitions are relevant remains open in K-03. | FR-09–FR-10, FR-15, FR-18; UC-04 |
| WF-E05 — Interviewer assigned | Authorized human | One or more interviewers are assigned to an application in the `Technical Interview` stage; access is bound to the assignment scope. Assignment is not a hiring decision. | FR-12, FR-18; UC-05 |
| WF-E06 — Scorecard submitted | Assigned interviewer | Required ratings and feedback are validated; interviewer/application reference and submission timestamp are recorded. Authorized recruiter/manager can review; no automatic decision is made. | FR-13–FR-14, FR-18; UC-05 |
| WF-E07 — Status notification created | System processing a successful human transition | Recipient, triggering transition, delivery status, and timestamp are tracked. Raw AI output, prompts, or internal assessment rationale are never sent to the candidate. | FR-15, FR-18; UC-08 |
| WF-E08 — Notification delivery outcome produced | System interacting with notification provider | Successful/failed delivery is recorded. Provider failure does not roll back a completed transition. Retry conditions remain open in K-03. | FR-15, FR-18; UC-08 |

Common tracking metadata consists of the relevant entity reference, actor/service, action, and timestamp, with input/output references or anomalies added depending on the event. Recipient contact details are used strictly in the required notification context; unnecessary candidate personal data is not copied into audit logs. Real candidate data, resumes, passwords, tokens, raw prompts, and provider responses are never committed to the repository.

## 6. Pending decision points and transition to Week 2

The following decision requests have been prepared; it is not claimed that they have been sent to or approved by the accountable owners.

| ID | Open topic / source discrepancy | Requested decision | Decision/work owner | Status |
|---|---|---|---|---|
| K-01 | The administrator transition contradiction in the earlier copy was resolved by Efe's 14 October W2-D01 decision. | Recruiter and relevant hiring manager perform transitions; administrator and services cannot. Oğuzhan's resource-scope review is additionally required. | Efe; review by Oğuzhan and Umut | Sources aligned; joint review open |
| K-02 | States exist; not all allowed/disallowed transition pairs, backward moves, reopenings, and same-state repeat requests are defined. | Specify permission, human role, preconditions, and error behavior for every state pair. | Oğuzhan / Efe; acceptance scenarios with Umut | Week 2 work |
| K-03 | FR-15 mentions only relevant state changes. The personnel plan names SendGrid; `ANALYSIS.md` R-04 and the requirements report leave the provider/delivery policy open. | Record the notification-producing transitions, candidate-safe messages, provider choice, resend behavior, and failure policy. | Oğuzhan / Emirhan; integration with Efe | Awaiting decision |
| K-04 | UC-05 exists; scorecard/assignment endpoints and detailed schemas are absent from current OpenAPI. | Clarify assigning roles, access, reassignment, and rating fields in Week 2; clarify the API contract in the corresponding design task. | Oğuzhan / Efe; Barkın and Umut | Open dependency |
| K-05 | Charter section 2 and the personnel plan differ on PM ownership. | In this 14 October work session, Oğuzhan confirmed that Efe is PM and Oğuzhan is responsible for workflow and risk tracking. Charter update should be tracked with Efe. | Efe / Oğuzhan | User confirmation recorded; source alignment open |

Technical proposals on the AI/PDF side are maintained in [AI/PDF boundaries](../../ai/AI_PDF_BOUNDARIES.md); this inventory does not approve those proposals. The detailed transition matrix, notification policy, and API implementation are not considered completed by this Week 1 deliverable.

## 7. Requirements and acceptance traceability

| Week 1 deliverable | Location in document | Review criterion |
|---|---|---|
| Workflow scope | Section 2 | Process boundary, dependencies, collaborators, and out-of-scope items are visible. |
| Candidate states | Section 3 | Five states defined; initial state is `Applied`; hiring state and AI processing status are separate. |
| RBAC and human control — W1-04 | Section 4 and K-01 | Five user roles and service boundary documented; Efe's W2-D01 decision for administrator and open joint review recorded. |
| Event inventory | Section 5 | Triggers, expected outcomes, and FR/UC links exist for all eight events. |
| Open decisions and carry-over work | Section 6 | Owners of decision requests and Week 2 dependencies are specified. |

Existing test links in the [requirements specification](../../planning/REQUIREMENTS_SPECIFICATION.md) are preserved: UC-04 transition/human control, UC-05 scorecard, UC-08 notification, and NFR-06 preservation of the application upon processing error. The existence of these tests is not evidence of a working implementation. This change is documentation only; application behavior, API schemas, and test code have not been modified.

## 8. Review and evidence record — 14 October 2026

| Check | Status |
|---|---|
| Document deliverable | Scope, states, actors, events, and open decisions prepared. Awaiting content review. |
| Source and format validation | 14 October: standard-library check via `python3 -`; verified 11 local links, duplicate headings, whitespace/tabs and conflict markers, five state names, and eight event IDs. PASS, exit code 0. This check does not replace team approval or application testing. |
| Application tests | Not run for this documentation change; no working workflow implementation is claimed. |
| Current repository comparison | 14 October: inspected GitHub `main` (`526ab09`) and downloaded current sources; `oguzhan_feat` was initially at `15d8cdc`, 38 commits behind. Current decisions were incorporated into this draft. |
| PR and document approval | Awaiting PR link and reviewer decision. |
| GitHub Project | Evidence link not yet added; to be tracked with Emirhan under W1-04 and the carry-over work item. Current status of historical `BLK-01` is unverified. |

Expected evidence for closure:

- [ ] Oğuzhan's content review and any corrections.
- [ ] Decision or tracking record from Efe and relevant owners regarding source discrepancies and carry-over items.
- [ ] `oguzhan_feat` → `main` PR link and human review.
- [ ] Acceptance/evidence link added to the Project item with Emirhan.

Until this evidence is evaluated against the [completion criteria in the personnel plan](../../PERSONEL_PLAN.md), the Week 1 goal is not marked as completed. The closure report dated 11 October is preserved as a historical record.

Week 2 details and current decision/evidence record: [WEEK_02_WORKFLOW.md](WEEK_02_WORKFLOW.md).
