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
    3. Implementation
      3.1 Authentication and RBAC
      3.2 Requisitions and applications
      3.3 Resume ingestion and AI assessment
      3.4 Pipeline and notifications
      3.5 Scorecards and administration
    4. Quality assurance
      4.1 Functional acceptance tests
      4.2 Non-functional tests
      4.3 Security and secrets checks
      4.4 Performance and CI evidence
    5. Release
      5.1 Deployment and configuration
      5.2 Documentation and demo
      5.3 Review and code freeze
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
2 (service/IAM/network and upload-contract review), 3 (separately authorized
implementation), 4 (synthetic authorization/upload/recovery checks) and 5
(manual deployment, connected health, frontend routing and rollback evidence).
Efe coordinates; Emirhan proposes cloud/security/cost choices; Barkın, Kaan and
Umut review their integration, processing and test responsibilities. AWS is the
provider direction; individual services remain open. This does not create a
new product feature, rebaseline PERT/Gantt, close W4-06 / Issue #26 or establish
deployment acceptance.
