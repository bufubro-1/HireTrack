# HireTrack — Work Breakdown Structure

**Version:** 1.0  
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
