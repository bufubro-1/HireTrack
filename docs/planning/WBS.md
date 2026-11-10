# HireTrack — Work Breakdown Structure

**Version:** 1.1 (6 November 2026 AWS transition addendum)

**Source:** [Requirements Engineering Plan](REQUIREMENTS_ENGINEERING_PLAN.md)

The WBS decomposes the requirements-delivery work into reviewable work packages.
It complements the [PERT network](../CMPE331/pert_chart.plantuml) and
[Gantt chart](../CMPE331/gantt_chart.plantuml).

```mermaid
mindmap
  root((HireTrack MVP))
    1. Requirements engineering
      1.1 Scope and stakeholders
      1.2 Functional requirements
      1.3 Non-functional requirements
      1.4 Use cases and diagrams
      1.5 Requirements specification
    2. Architecture and design
      2.1 Data model and audit trail
      2.2 API and UI contracts
      2.3 RBAC and security design
      2.4 AI and resume-processing design
      2.5 AWS service and upload-contract decisions
    3. Implementation
      3.1 Authentication and RBAC
      3.2 Requisitions and applications
      3.3 Resume ingestion and AI assessment
      3.4 Pipeline and notifications
      3.5 Scorecards and administration
      3.6 AWS upload and runtime integration
    4. Quality assurance
      4.1 Functional acceptance tests
      4.2 Non-functional tests
      4.3 Security and secrets checks
      4.4 Performance and CI evidence
      4.5 AWS staging authorization and recovery acceptance
    5. Release
      5.1 Deployment and configuration
      5.2 Documentation and demo
      5.3 Review and code freeze
      5.4 AWS rollback and final access evidence
```

| WBS package | Primary outputs | Owner roles |
|---|---|---|
| 1. Requirements engineering | Baseline requirements, WBS, use cases, specification, test traceability | Product Owner, QA, Backend |
| 2. Architecture and design | Data/API/UI/RBAC/AI designs | Backend, Frontend, AI, DevOps |
| 3. Implementation | Working, human-controlled ATS capabilities | All engineering roles |
| 4. Quality assurance | Functional/NFR evidence, security and performance results | QA, DevOps, all engineers |
| 5. Release | Deployable MVP, documentation, demo evidence | Project Manager, DevOps, all engineers |

## AWS transition — AWS-DOC-01

The [AWS transition record](../architecture/AWS_TRANSITION.md) applies to packages
2 (service/IAM/network and upload-contract review), 3 (implementation tracked
with its own evidence), 4 (synthetic and live authorization/upload/recovery checks) and 5
(manual deployment, connected health, frontend routing and rollback evidence).
Efe coordinates; Emirhan proposes cloud/security/cost choices; Barkın, Kaan and
Umut review their integration, processing and test responsibilities. AWS is the
provider direction; individual services remain open until the owners record
them. No new product feature or deployment acceptance is implied.

**AWS-PLAN-02 — 6 November execution schedule:** The user targets completion of
AWS setup today and reports implementation underway. The [project plan](../PROJECT_PLAN.md)
is the task/acceptance source: AWS-01 setup/current-version staging (6 November,
Emirhan; packages 2/5), AWS-02 upload/runtime integration (6–13 November, Efe;
packages 2/3), AWS-03 live quality gate (16–20 November, Umut; package 4; report
22 November), AWS-04 demo/rollback/freeze (23–27 November, Emirhan; package 5;
acceptance 29 November), AWS-05 release evidence (30 November, Efe; package 5).
These supplement all existing product deliverables. W4-06 / Issue #26 and
DEP-01 remain linked until their actual acceptance evidence is recorded;
target dates are not proof of completion or staff-effort estimates.
