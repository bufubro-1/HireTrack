# HireTrack — Requirements Engineering Plan

**Version:** 1.1
**Date:** 10 October 2026
**Scope baseline:** [Project Charter](../CMPE331/CHARTER.md) and [Requirements Definition Report](../REQUIREMENTS.md)

## Purpose

This plan defines how HireTrack MVP requirements are elicited, specified,
validated, traced, and changed. AI assessments are decision support only; no
requirement permits an AI service to reject an applicant, make an offer, or make
a hiring decision independently.

## Deliverable approach

| Deliverable | Location | Accountable role | Validation |
|---|---|---|---|
| Scope and high-level functional/non-functional requirements | `docs/REQUIREMENTS.md` | Product Owner / Backend | Charter scope review |
| Work breakdown structure | `docs/planning/WBS.md` | Project Manager | Work-package and ownership review |
| Detailed use cases and diagram | `docs/requirements/` | Backend, Workflow, QA | Actor, flows, acceptance criteria, and diagram review |
| Functional and non-functional acceptance tests | `backend/tests/requirements/` | QA | At least one automated test per use case and testable NFR |
| Requirements specification | `docs/planning/REQUIREMENTS_SPECIFICATION.md` | Product Owner / QA | Traceability and link review |

## Work plan and milestones

| Step | Target date | Output | Completion criterion |
|---|---:|---|---|
| Confirm scope and stakeholders | 06 October | Charter and baseline requirements | In-scope and out-of-scope items are explicit |
| Define WBS and use cases | 07–08 October | WBS, UC-01…UC-08, diagrams | Every use case has an actor, preconditions, flows, and acceptance criteria |
| Design acceptance tests | 08–09 October | Failing functional and NFR tests | Each use case and testable NFR is traceable to at least one test |
| Review specification | 10–11 October | Markdown specification | FR/NFR, use case, test, and open-decision links are recorded |

See the [PERT network](../CMPE331/pert_chart.plantuml) for dependencies and
critical path, the [Gantt chart](../CMPE331/gantt_chart.plantuml) for dates,
and the [staffing plan](../PERSONEL_PLAN.md)
for weekly ownership.

## Roles and review

| Role | Responsibility |
|---|---|
| Product Owner | Approves business value, scope, and priority |
| Backend/Data | Confirms API contracts, validation, data handling, and RBAC feasibility |
| Workflow Engineer | Confirms pipeline rules and human-decision controls |
| AI Pipeline Engineer | Confirms advisory output, uncertainty, and audit boundaries |
| QA Engineer | Defines acceptance criteria, negative cases, and test traceability |
| DevOps/Security Engineer | Confirms secrets, access, deployment, and quality NFRs |

A requirement becomes a baseline only after Product Owner review and review by
at least one technical or QA representative.

## Change and traceability control

1. A change request records its rationale, affected FR/NFR/use cases/tests,
   owner, and priority.
2. The team assesses Charter scope impact and compliance with the human-control
   rule for AI.
3. An accepted change updates its use case, test, and specification in the same
   pull request.
4. The pull request contains test evidence and any unresolved decision or risk.

## Risks and quality gates

| Risk | Mitigation | Quality gate |
|---|---|---|
| AI output is interpreted as a decision | Advisory labelling and mandatory human actor | An AI identity cannot transition an application to Offer/Rejected |
| Excessive candidate-data retention | Synthetic test data and data minimisation | No resume, token, or real candidate data is committed |
| Unauthorised access | JWT/RBAC acceptance tests | Missing credentials return 401 and insufficient permissions return 403 |
| Ambiguous workflow | Explicit transition table and alternate flows | Invalid transition returns 422 |

## Success criterion

The package is complete when every use case has testable acceptance criteria and
at least one mapped test, every testable NFR has a mapped test, and the initial
tests visibly fail until the corresponding behaviour is implemented.
