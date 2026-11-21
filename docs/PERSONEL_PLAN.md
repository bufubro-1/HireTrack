# HireTrack — Personnel-Based Weekly Target Plan

**Plan period:** 5 October 2026 – 30 November 2026
**Weekly work capacity:** 15–20 hours per team member
**Work rhythm:** Tasks start on Monday; targets, evidence, and blockers are reviewed on Sunday.

## Team and Responsibilities

| Team member         | Role                      | Primary responsibility                                                                  |
| --------------------| --------------------------| ----------------------------------------------------------------------------------------|
| Efe Emin Uzundemir | PM and Backend/Data       | Project coordination, FastAPI APIs, MongoDB data model, and RBAC                        |
| Oğuzhan Yıldırtan  | Workflow Engineer         | Candidate workflow, pipeline state transitions, scorecard assignment rules, and notification events |
| Barkın Yılmaz      | Frontend                  | Candidate application portal, recruiting dashboard, evaluation UIs, and client state    |
| Kaan Efe Taş       | AI Pipeline               | PDF processing, AI-assisted assessment, embedding matching, and audit records           |
| Umut Ergin Kaya    | QA and Test Automation    | Unit/integration/BDD tests, test evidence, and mock infrastructure                      |
| Emirhan Sandal     | DevOps, Cloud and Security | GitHub Project management, AWS service/deployment design, CI/CD, storage, security configuration, cost proposal, SonarCloud, and k6 |

## Technology Baseline

| Area | Selection |
|---|---|
| Backend | Python, FastAPI, Pydantic |
| Frontend | React, TypeScript, Vite, Tailwind CSS, Zustand, Axios, Lucide Icons, `@hello-pangea/dnd` |
| NoSQL database | MongoDB Atlas is retained; connectivity/network suitability to the AWS region will be verified, no cluster migration decision |
| File storage | Private object storage on AWS; S3 proposal is open. PDF bytes in object store, metadata in MongoDB; current upload draft is GCS-specific |
| Hosting | AWS; EC2/ECS Fargate for FastAPI and frontend hosting service are not yet selected |
| Secrets | AWS secret management; Secrets Manager/Parameter Store options and runtime access are open |
| PDF and async processing | PyMuPDF and FastAPI `BackgroundTasks`; processing status, errors, and audit records in MongoDB |
| AI and embedding | Provider adapter layer, OpenAI or Gemini as first valid provider; semantic matching with MongoDB Atlas Vector Search |
| Notifications | SendGrid |
| Quality and delivery | Pytest, Behave, SonarCloud, k6, and GitHub Actions |

## Weekly Targets

**6 November 2026 — AWS-DOC-01:** The Week 1–4 rows below are original historical targets; GCP references reflect the baseline of that period. The current direction is AWS and service choices remain an open decision. The [transition record](architecture/AWS_TRANSITION.md) defines the current acceptance gates; historical targets are not considered completed or verified on AWS.

| Week | PM + Backend/Data - Efe | Workflow Engineer — Oğuzhan | Frontend — Barkın | AI Pipeline — Kaan | QA — Umut | DevOps & Security — Emirhan |
|---|---|---|---|---|---|---|
| **1 — 5–11 October** | Sets up backlog/GitHub Project; completes requirements approval, data entities, RBAC, and API drafts. | Defines workflow scope, candidate states, and event inventory. | Defines user flows and screen inventory. | Defines AI/PDF boundaries, data minimization, and audit requirements. | Prepares acceptance criteria and BDD scenario draft. | Prepares GCP project access, quality checks, and CI plan. |
| **2 — 12–18 October** | Completes risk register, MongoDB collection/index design, and permission matrix. **From Week 1:** Records traceable evidence for requirements baseline approval. | Clarifies pipeline state/transition rules, scorecard assignment rules, and notification events. **From Week 1:** Completes workflow scope and event inventory based on documented candidate states and human control; records contribution or review evidence. | Translates candidate, recruiter, and interviewer screen flows into designs. **From Week 1:** Completes user flows and candidate/recruiter/interviewer screen inventory in a clear deliverable. | Defines profile/assessment schema and embedding approach. **From Week 1:** Submits AI/PDF boundaries, data minimization, and audit proposals for Efe's approval; documents decisions. | Writes BDD scenarios for critical journeys. **From Week 1:** Produces BDD scenario draft linked to acceptance criteria; records owners for observations in the Week 1 QA report. | Designs Cloud Run, Firebase, GCS, and Secret Manager architecture. **From Week 1:** Sets up GitHub Project and imports W1-02 backlog, resolves `BLK-01` access blocker; verifies GCP project access, documents quality checks and CI plan with evidence links. |
| **3 — 19–25 October** | Conducts sprint check; builds FastAPI skeleton, MongoDB connection, and OpenAPI contract. | Prepares transition contract and transition acceptance criteria. | Sets up Vite skeleton, shared components, and routing. | Builds provider adapter interface and PyMuPDF prototype. | Sets up Pytest/Behave infrastructure and synthetic mock data. | Sets up GitHub Actions, staging environment, and secret management. |
| **4 — 26 October–1 November** | Completes JWT, password hashing, role permissions, user APIs, and job requisition APIs. | Verifies workflow rules for alignment with auth/RBAC and job requisition flows. | Develops login, role-based screens, and job requisition creation/publishing flows. | Implements AI job record model and error states. | Adds Auth/RBAC and job requisition management tests. | Performs Cloud Run API and Firebase Hosting staging deployment. |
| **5 — 2–8 November** | Develops application APIs, resume metadata, and provider-independent upload validation; verifies current API/Atlas version for AWS-01 today, starts AWS-02 contract and integration. | Verifies initial application state and error flows; reviews that new infrastructure does not alter human-controlled transition rules. | Develops job list, application form, and PDF upload screens; verifies AWS-01 frontend build/API origin and SPA routes, binds AWS-02 upload client to reviewed contract. | Implements PyMuPDF text extraction and `BackgroundTasks` status/error recording; develops verified object reading and interruption recovery for AWS-02. | Adds local/synthetic application and upload validation success/error/retry tests; participates in AWS-01 health/access checks today. | Implements provider-independent CI quality gates; records AWS service/region/budget decision with Efe and **targets completing AWS-01 setup today on 6 November**: IAM/OIDC, private storage, secrets/network/logs, and manual staging deployment of current API/frontend version. |
| **6 — 9–15 November** | Coordinates design report submission; develops assessment/audit APIs and filtering; ties AWS-02 upload contract/real object integration to the **13 November** interim delivery. | Verifies human-controlled pipeline rules and AI output visibility; reviews AWS-02 application/error scope. | Develops recruiter candidate detail and AI assessment screens; verifies AWS-02 signed upload/completion, CORS, and error behaviors against live API. | Implements embedding matching, structured assessment, and anomaly recording; verifies AWS-02 extraction from the exact verified object, interruption/failure recovery, and retry safety. | Adds AI/PDF failure and audit tests; verifies AWS-02 live upload auth/byte/retry tests at the **13 November** staging interim delivery. | Completes AWS monitoring, configuration, and staging security review; provides AWS-02 object/secret/IAM/retention decisions and same-commit deploy evidence; prepares current AWS architecture diagrams for the **15 November** design submission. |
| **7 — 16–22 November** | Completes pipeline, scorecard, and notification APIs; fixes AWS-03 live integration defects. | Accepts pipeline transitions, scorecard assignment, and notification events end-to-end. | Develops Kanban pipeline, interviewer scorecard, and recruiter review screens; participates in AWS-03 live flow testing. | Verifies uncertainty/explanation rules in AI outputs and AWS interruption recovery. | **AWS-03 / 16–20 November:** Completes end-to-end BDD, integration, authorization/regression tests on AWS staging; prepares test report with actual results on **22 November**. | Completes SonarCloud, secret scanning, and k6 measurement for AWS-03; provides environment/SHA, permission/log, and measurement evidence. |
| **8 — 23–29 November** | Leads demo, bug prioritization, critical fixes, and **27 November code-freeze** check; evaluates AWS-04 acceptance on **29 November**. | Completes end-to-end workflow check and demo scenario. | Completes usability fixes and demo preparation. | Completes AI error/fallback verification and synthetic demo data. | Completes AWS-04 full regression, acceptance testing, and test evidence. | **AWS-04 / 23–27 November:** Completes AWS demo deployment, rollback runbook/rehearsal to previous working application version, and performance evidence. |
| **9 — 30 November** | **AWS-05:** Completes code delivery, release tag, and closure record; links deployment/test/decision evidence to the final release. | Delivers workflow/audit evidence. | Verifies final frontend release. | Delivers AI/audit verification record. | Delivers final test summary. | Completes AWS-05 final AWS deployment/access and Atlas health verification, and release/rollback references. |

**6 November 2026 — PR #52 P2 review fix:** In accordance with the [review finding](https://github.com/bufubro-1/HireTrack/pull/52#discussion_r4491494918), Week 5's provider-independent deliverables are preserved: Efe advances application API/metadata/validation development, Umut advances local/synthetic application and upload validation tests, and Emirhan advances CI quality gates without waiting for AWS service selection. These are not treated as deferred or completed; PR/test and acceptance evidence are tracked in each owner's weekly report for the same week. Local or mock results do not constitute live upload/staging acceptance; the AWS-specific upload contract, real object verification, and staging deployment await separate decision/implementation/acceptance gates in the [transition record](architecture/AWS_TRANSITION.md).

**AWS-PLAN-02 — setup today and cross-week tracking:** The user reported that they aim to complete setup **today on 6 November** and that implementation is underway. The single owner, prerequisite, date, and acceptance evidence for tasks AWS-01–05 are in the [current project plan](PROJECT_PLAN.md). Week 5's API development, local/synthetic testing, and CI deliverables are preserved; AWS-specific live upload integration is tracked under AWS-02 for 6–13 November, and live quality acceptance of the full product is tracked under AWS-03 for 16–20 November. Targets are not completion claims; if setup or the 13 November interim delivery slips, Emirhan/Efe record the blocker and impact on the following week on the same day.

## Control and Delivery Rules

**AWS transition responsibilities (6 November):** Efe coordinates service decisions and schedule impact; Emirhan executes cloud/security setup, Barkın executes frontend/API origin and SPA routing, Kaan executes PDF/AI continuity, and Umut executes local and live acceptance tests. Service/region/budget and access decisions are recorded today prior to AWS-01 setup. Data migration needs and the future of GCP resources are subjects for separate decisions/authorizations. Targets are not considered completed and capacity is not considered verified until actual status and effort are reported.

Efe's Week 2 tasks, risks, items awaiting decision, and acceptance evidence
are tracked in the [Week 2 work record](reports/efe/WEEK_02_EFE.md).

- Every Monday, the PM defines the week's work packages; Emirhan moves them to `Ready` status in the GitHub Project. Every Sunday, the relevant PRs, test results, acceptance evidence, and blocker records are reviewed.

**Ownership change (11 October 2026):** GitHub Project setup and management were transferred from Efe to Emirhan. The Week 1 row above reflects the original target evaluated at closure; the current owner of open task W1-02 and blocker `BLK-01` is Emirhan.

**AI/PDF decision ownership (14 October 2026):** The phrase "Submits ... for Efe's approval" in the Week 2 row above is a record of the initial plan. PDF numerical limits, AI data minimization implementation details, AI audit fields/events, and the embedding decision belong to Kaan; they are not yet considered approved. Efe reviews for API/data integration, and Emirhan reviews for security and storage boundaries. Open decisions are tracked in [Efe's Week 2 record](reports/efe/WEEK_02_EFE.md).
- Every development task is carried out on a feature branch. Code is not merged into `main` without review and relevant automated tests.
- Official submission dates: Requirements Definition **11 October**, Analysis Report **18 October**, Design Report **15 November**, Test Report **29 November** *(updated 19 November 2026 from 22 November)*, codebase **30 November**.
- AI assessments are decision support only. `Offer` and `Rejected` transitions can only be performed by an authorized human user.
- Real candidate data, resumes, access keys, tokens, or `.env` files are never added to the source repository. Synthetic data is used in demos and tests.

## Weekly Completion Criteria

A target is considered complete only when the following conditions are met:

1. The relevant GitHub Project item and acceptance criteria have been updated.
2. Required code has been reviewed via PR and merged into `main`, or the documentation deliverable has been approved.
3. Relevant automated tests pass; for design work where tests are not applicable, the decision/evidence is documented.
4. Any known risk, dependency, or blocker is visible in the project record.

## PERT and Gantt Link

The expected durations, dependencies, and critical path of the weekly work packages in this file
are shown in the [PERT network](CMPE331/pert_chart.plantuml); their dates and milestones
are shown in the [Gantt chart](CMPE331/gantt_chart.plantuml). Any scope change on the critical
path is evaluated by the PM by removing an equivalent task within the same duration.
