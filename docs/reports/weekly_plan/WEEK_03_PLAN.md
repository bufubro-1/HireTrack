# HireTrack — Week 3 Kickoff Plan

**Period:** October 19–25, 2026
**Coordination owner:** Efe Emin Uzundemir
**Baseline:** [personnel plan](PERSONEL_PLAN.md), [Week 2 closure](reports/closure/WEEK_02_CLOSURE_2026-10-18.md), [PERT network](CMPE331/pert_chart.plantuml), [Gantt chart](CMPE331/gantt_chart.plantuml)

Efe's actual completed tasks, open decisions, and test evidence for this week
are tracked in the [individual Week 3 report](reports/efe/WEEK_03_REPORT.md).

Existing Vite routing, synthetic QA fixtures, CI, and OIDC deploy workflows do not count as new kickoff work. Each owner links their PR, test/decision evidence, and blockers to the Project #2 item managed by Emirhan; if access is unavailable, they record that explicitly.

## Owner, Output, and Acceptance

| Owner | Output by October 25 | Acceptance Evidence | Prerequisite / Boundary |
|---|---|---|---|
| **Efe — PM, Backend/Data** | Sprint control; progress from existing FastAPI health baseline to MongoDB connection lifecycle and OpenAPI implementation boundary | Unconfigured/unreachable/connected health tests on Python 3.12; secret URI absent from responses/logs; PR/OpenAPI review for contract changes | Live `ok/connected` is not claimed before Atlas URI, network access, and secret delivery are decided with Emirhan as `DEP-01`. Auth/requisition APIs are Week 4 work. |
| **Oğuzhan — Workflow** | Turn the six human transitions and role/resource boundary into a contract; close assignment, scorecard, and notification decisions | 25-pair matrix, authorized/unrelated manager and AI rejection examples; requirement–UC–analysis–OpenAPI alignment with Efe; Umut QA review | Preferences on `origin/oguzhan/week-two-closure-decisions` are tied to shared acceptance and PR review. Criteria names, assignment lifecycle, and retry/outbox decision remain open. |
| **Barkın — Frontend** | Bind shared components and persona screen states on the existing Vite/routing foundation to the approved design | Component/route review for candidate/recruiter/interviewer, regression of existing 36 tests plus new behavior tests, empty/error/uncertainty states | Live auth, application, and scorecard integration depend on backend endpoints; mockups are not backend RBAC evidence. Candidates never see AI scores. |
| **Kaan — AI Pipeline** | Adapter interface and PyMuPDF prototype; synthetic TR/EN PDFs and mock provider only | Pass/fail tests for PDF type/signature, 5 MB, 10 pages, and ~30,000 character limit; anomaly, uncertainty, and safe audit example | Gemini free tier `allows_real_data=false`; real candidate data is never transmitted. Byte interpretation and truncation/`422` distinction are finalized in Efe's API review. |
| **Umut — QA** | Expand existing Pytest/Behave baseline with authorization/dependency examples; separate working and pending scenarios | Python 3.12 command/CI result, synthetic auth/role fixtures, `QA-W2-001` re-check when endpoint arrives, requirement–UC–test traceability | Baseline BDD record is 1 PASS, 1 FAIL, 40 PENDING; a 404 on a missing endpoint is not an expected 401 pass. |
| **Emirhan — DevOps/Security** | Verify existing CI/OIDC deployment; staging secret/Atlas design with Efe and Project evidence | Commit-SHA CI/deploy run, authenticated staging health, Secret Manager permission review; Project link or access blocker | A workflow file/private revision is not live Atlas acceptance. Secrets, `.env`, real PDFs, and tokens never enter the repository. |

## Shared Decision and Delivery Sequence

1. **October 18–19:** Efe reported completing the human review and PDF/Learn submission of the analysis report; this is recorded in the [closure addendum](reports/closure/WEEK_02_CLOSURE_2026-10-18.md). The Learn receipt was not observed in this environment. Merging the analysis branch into `main` and linking Project evidence are tracked separately.
2. **October 19–20:** Efe/Emirhan verify the validity of the Atlas credential remaining in Git history via a private channel; if necessary, they rotate the password or disable the user and inspect access logs. Secrets and full URIs are never written into any report or Project item. Efe/Oğuzhan reconcile W2-D01 and assignment authorization; Efe/Emirhan reconcile W2-D02/D03 and R-02 retention; Kaan/Efe reconcile PDF/API details. Umut and Barkın review the affected test/UI contracts.
3. **October 20–23:** Owners prepare independent outputs on their branches for PRs. Efe coordinates OpenAPI conflicts; unaccepted proposals are not assumed for implementation.
4. **October 23–25:** Emirhan collects Project links and CI/staging results. Efe evaluates PR, test, decision, and blocker evidence during the Sunday check.

## Schedule Decision and Open Risks

**October 18, 2026 — Efe Emin Uzundemir decision:** Efe approved the PERT/Gantt schedule as canonical in this working conversation. Current sources are the [PERT network](CMPE331/pert_chart.plantuml) and [Gantt chart](CMPE331/gantt_chart.plantuml). The October 18 analysis deadline, October 19–25 Week 3 period, and `A → B → C → D → F → H → I` critical path are authoritative. The October 19 analysis baseline, October 26 design baseline, and alternative critical path in the [Project Plan](PROJECT_PLAN.md) are not the active management schedule. This decision does not mean the analysis report has been submitted or PRs have been accepted.

**October 18, 2026 — hosting decision:** Efe approved aligning the earlier Render/AWS App Runner selection in [Charter §4](CMPE331/CHARTER.md) to Cloud Run. This matches the current personnel plan and staging workflow; Atlas connectivity and live acceptance require separate evidence.

**Schedule dependency:** In PERT, E (AI/PDF) starts on November 2 while D (core ATS) finishes on November 6. This overlap is only possible if D's application contract is delivered before E starts; if that interim deliverable is absent on November 2, E/G and the critical path are recalculated. Full completion of D is not interpreted as the entry gate for E.

**Carry-over risks:** Validity of the Atlas credential in Git history (Efe/Emirhan), R-02 retention/deletion, R-04 notification retry, W2-R07 upload ownership, W2-R08 transition resource authorization, W2-R11 Atlas health, and QA-W2-001 requisition endpoint. Owners and mitigations are located in [Efe's record](reports/efe/WEEK_02_EFE.md), the [workflow record](reports/oguzhan/WEEK_02_WORKFLOW.md), and the [closure report](reports/closure/WEEK_02_CLOSURE_2026-10-18.md).
