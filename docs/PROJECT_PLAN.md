# HireTrack — Project PERT and Gantt Plan

**Version:** 1.0  
**Planning window:** 06 October 2026–30 November 2026  
**Release target:** Demo-ready MVP  
**Source:** [Project Charter](CMPE331/CHARTER.md) and [Requirements Definition Report](REQUIREMENTS.md)

## 1. Planning assumptions

* The MVP contains every Charter in-scope capability and excludes Charter out-of-scope items.
* The Product Owner and six Charter engineering roles are available for regular parallel work.
* Python/FastAPI is the backend baseline; React/TypeScript/Vite is the frontend baseline.
* A demo-ready MVP includes end-to-end deployment, automated test evidence, and human-reviewed AI assistance; it is not a claim of full production certification.

## 2. Work breakdown structure

| ID | Work package | Primary owner | Dependencies | Completion evidence |
|---|---|---|---|---|
| A | Kick-off, scope baseline, requirements elicitation | Project Manager, Product Owner, QA | — | Approved requirements baseline and backlog |
| B | Requirement analysis: use cases, RBAC, workflow rules | Backend, Frontend, QA | A | Analysis artefacts and transition/permission baseline |
| C | Architecture, data model, API/UI design, environment foundation | Backend, Frontend, AI, DevOps | B | Design baseline and working CI skeleton |
| D | Core ATS: authentication, RBAC, job requisitions, applications | Backend, Frontend | C | Protected core user journeys work end-to-end |
| E | Resume ingestion, AI assessment, and audit logging | AI, Backend | C, D | Auditable PDF-to-assessment flow with failure handling |
| F | Pipeline, scorecards, and notifications | Workflow, Frontend, Backend | D | Human-controlled workflow and interview feedback flow |
| G | Integration, automated testing, security and performance checks | QA, DevOps, all engineers | E, F | Test, quality, security, and k6 evidence |
| H | Stabilization, demo deployment, and code freeze | All team members | G | Demo-ready deployed MVP and final documentation |

## 3. PERT network and critical path

```mermaid
flowchart LR
    A[A — Requirements baseline<br/>Week 1] --> B[B — Requirement analysis<br/>Week 2]
    B --> C[C — Design and CI foundation<br/>Week 3]
    C --> D[D — Core ATS<br/>Weeks 4–5]
    D --> E[E — AI, resume, audit<br/>Weeks 5–6]
    D --> F[F — Pipeline, scorecards, notifications<br/>Weeks 6–7]
    E --> G[G — Integration and quality<br/>Week 7]
    F --> G
    G --> H[H — Stabilization and demo release<br/>Week 8]
```

The critical path is **A → B → C → D → E → G → H**. Package F executes in parallel with E and must complete before integration begins.

## 4. Gantt schedule

```mermaid
gantt
    title HireTrack — Eight-week Demo-ready MVP Plan
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b

    section Requirements and analysis
    Kick-off, elicitation and backlog                 :a1, 2026-10-06, 5d
    Requirements baseline approved                    :milestone, a2, 2026-10-12, 0d
    Use cases, RBAC and workflow analysis             :a3, 2026-10-13, 7d
    Analysis baseline approved                         :milestone, a4, 2026-10-19, 0d

    section Design and platform foundation
    Architecture, MongoDB, API and UI design          :b1, 2026-10-20, 7d
    CI/CD, environments, quality tooling              :b2, 2026-10-20, 7d
    Design baseline approved                           :milestone, b3, 2026-10-26, 0d

    section Core implementation
    FastAPI authentication and RBAC                    :c1, 2026-10-27, 7d
    React job and application flows                    :c2, 2026-10-27, 7d
    Job requisitions and application APIs              :c3, 2026-11-03, 7d
    PDF ingestion and text extraction                  :c4, 2026-11-03, 7d
    AI matching, gaps and audit records                :c5, 2026-11-10, 7d
    Pipeline state controls and notifications          :c6, 2026-11-10, 7d
    Interview assignment and scorecards                :c7, 2026-11-10, 7d

    section Quality and release
    End-to-end integration and BDD tests               :d1, 2026-11-17, 4d
    Security review, SonarCloud and k6                 :d2, 2026-11-17, 4d
    Testing report complete                            :milestone, d3, 2026-11-21, 0d
    Defect resolution and demo deployment              :d4, 2026-11-24, 7d
    Demo-ready MVP and code freeze                     :milestone, d5, 2026-11-30, 0d
```

## 5. Milestone controls

| Milestone | Date | Exit criteria |
|---|---:|---|
| Requirements baseline | 12 Oct | Requirements are numbered, testable, traceable, and approved by the Product Owner. |
| Analysis baseline | 19 Oct | Roles, workflow rules, core use cases, and unresolved technical parameters are recorded. |
| Design baseline | 26 Oct | FastAPI, data, API, UI, AI, storage, and deployment interfaces have implementation owners. |
| Feature-complete MVP | 16 Nov | All in-scope functional flows are integrated in a deployable environment. |
| Quality evidence complete | 21 Nov | Automated tests, BDD checks, security review, SonarCloud, and k6 results are available. |
| Demo-ready MVP | 30 Nov | Critical defects are resolved, documentation is current, and end-to-end demonstration succeeds. |

## 6. Tracking and risk management

* Create one GitHub Project issue or epic for every A–H work package and link dependent work explicitly.
* Review critical-path status, blockers, and evidence at least weekly; reassign parallel work before changing the final milestone.
* Treat AI provider availability, PDF extraction failures, integration defects, and candidate-data exposure as project risks. Record mitigations in the relevant issue and do not use real candidate data in development or demonstrations.
* A work package is complete only when its completion evidence is attached to its pull request or project issue.
