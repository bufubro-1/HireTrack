# HireTrack Documentation

**16 November 2026 — AI-DELIVERY-01:** Efe accepted the [transport and reanalysis implementation directions](decisions.md#ai-delivery-01--transport-and-reanalysis-decisions--16-november-2026) for #99/#100: HTTPX, bounded synthetic verification, separate active/published references, combined result/run status, one active run and a quality-gated 768-dimensional embedding candidate. Emirhan/Kaan review and Barkin's API/UI confirmation remain pending; this record does not establish implementation, authorize live execution or enable the worker.

**14 November 2026 — SDD-01 TA revision:** The [design report](CMPE331/SOFTWARE_DESIGN_REPORT.md) now has a contents list, figure index and 17 embedded PNG diagrams with SVG/source links, including workflow, interview/scorecard, storage and worker module views. [Named decision attribution](decisions.md#sdd-review-01--decision-attribution--14-november-2026) separates responsibility from recorded approval; [verification evidence](design/VERIFICATION.md) is separate from the report narrative. The deployment model follows the already confirmed Stockholm AWS-REGION-01 decision. TA approval and external submission remain pending.

Local integration QA: [INT-01 Docker runbook and setup checkpoint](reports/umut/INT01_DOCKER_RUNBOOK.md) (#79; prerequisite for #80).

This directory holds course deliverables, product contracts, and weekly work evidence in one place. For a current decision, read the primary source below first; weekly reports reflect the state as of the date they were written. Mentioning a branch or file in a report does not mean the work has been merged into `main` or accepted.

## Start Here First

**10 November 2026 — SDD-D01:** The user accepted the remaining workflow, authorization, scorecard, S3 integrity/grant, durable outbox/worker, SES sandbox, retention, audit, AI-version and quality design choices. The [dated decision](decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026) and [design report](CMPE331/SOFTWARE_DESIGN_REPORT.md) supersede the corresponding earlier open alternatives; implementation, API alignment and independent team review remain pending.

**10 November 2026 — AWS-MVP-01:** The user accepted a classroom/demo deployment on one EC2 host in Frankfurt: self-hosted frontend/API/worker, AWS public-IP HTTPS, private S3 and Parameter Store SecureString, with Atlas retained in GCP Belgium. USD 160 credit is user-reported; live setup remains unverified. The [current AWS decision](architecture/AWS_TRANSITION.md#aws-mvp-01--accepted-course-demo-design--10-november-2026) supersedes the older open service choices below; [decision ownership](decisions.md#aws-mvp-01--accepted-course-demo-deployment-design--10-november-2026) and the [design report](CMPE331/SOFTWARE_DESIGN_REPORT.md) distinguish approved direction from pending implementation and review.

**6 November 2026 — AWS-DOC-01:** The current cloud target is AWS; service selection remains open. The [AWS transition record](architecture/AWS_TRANSITION.md) is the primary source for service options, owners, risks, and acceptance gates. Dated GCP reports are historical evidence; the manual GCP workflow and GCS upload contract have not yet been adapted to AWS. AWS deployment is not verified.

**AWS-PLAN-02 — current working target:** The user aims to complete the AWS setup **today on 6 November**; implementation is in progress. The [project plan](PROJECT_PLAN.md) is the Week 5–9 record of dates, owners, dependencies, and acceptance criteria for tasks AWS-01–05; the personnel plan, WBS, and PERT/Gantt are bound to this schedule. Targets are not considered complete until actual service choices, setup, and test evidence are recorded.

Frontend agent continuation: [Frontend handoff](frontend/FRONTEND_HANDOFF.md) records Barkın's scope, current branch/PRs, verification and remaining integration gates. Recheck its dated snapshot before acting. [UI Spec Lite draft PDF](../output/pdf/UI_SPEC_LITE.pdf) is an export; the Markdown source remains authoritative.

| Topic | Primary source | Supporting source |
|---|---|---|
| Course deliverables and scope | [CMPE 331 syllabus](CMPE331/syllabus.md), [Charter](CMPE331/CHARTER.md) | [Requirements specification](planning/REQUIREMENTS_SPECIFICATION.md) |
| Product behavior and authorization | [Requirements](REQUIREMENTS.md), [use cases](requirements/USE_CASES.md) | [Analysis](ANALYSIS.md), [OpenAPI](../api/openapi.yaml) |
| Ownership and weekly targets | [Personnel plan](PERSONEL_PLAN.md), [current AWS task and weekly plan](PROJECT_PLAN.md) | [WBS](planning/WBS.md); [historical Week 4 plan](reports/weekly_plan/WEEK_04_PLAN.md) |
| Shared decisions and PR review | [Open decision and review queue](decisions.md) | [Weekly report template](reports/WEEKLY_REPORT_TEMPLATE.md) |
| AWS transition and open service decisions | [AWS transition record](architecture/AWS_TRANSITION.md) | [Charter](CMPE331/CHARTER.md), [personnel plan](PERSONEL_PLAN.md) |
| Dates and dependencies | [PERT network](CMPE331/pert_chart.plantuml), [Gantt chart](CMPE331/gantt_chart.plantuml) | [Project plan decision summary](PROJECT_PLAN.md) |
| Latest status and carried-over work | [Week 3 closure](reports/closure/WEEK_03_CLOSURE_2026-10-25.md) | [Week 2 closure](reports/closure/WEEK_02_CLOSURE_2026-10-18.md) |

For the schedule, `CMPE331/pert_chart.plantuml` and `CMPE331/gantt_chart.plantuml`
are authoritative. `PROJECT_PLAN.md` explains the AWS-01–05 date/prerequisite/acceptance table and the earlier schedule decision.
See the relevant dated report for acceptance and external submission evidence.

## Course Deliverables and Analysis

- **Software testing:** [Course testing report](CMPE331/SOFTWARE_TESTING_REPORT.md), [requirements matrix](tests/coverage/TRACEABILITY_MATRIX.md), [code coverage](tests/coverage/CODE_COVERAGE.md), [non-functional results](tests/non-func-tests/RESULTS.md), [security & penetration assessment](tests/non-func-tests/SECURITY_AND_PENTEST.md), [SonarQube evidence](tests/quality/SONARQUBE.md), and [TDD evidence](tests/quality/TDD_EVIDENCE.md).
- **Software design — SDD-01:** [Software Design Report](CMPE331/SOFTWARE_DESIGN_REPORT.md) and [editable UML models and rendering guide](design/README.md) cover component/deployment architecture, implementation and target class models, all eight use-case sequences, and NFR design decisions. Human review is pending; design coverage does not imply implemented features or verified AWS deployment.
- **Requirements definition:** [Requirements](REQUIREMENTS.md), [use case definitions](requirements/USE_CASES.md), [use case diagram](requirements/USE_CASE_DIAGRAM.puml), [requirements specification](planning/REQUIREMENTS_SPECIFICATION.md), and [requirements engineering plan](planning/REQUIREMENTS_ENGINEERING_PLAN.md).
- **UC-06 QA scope — #105:** [Recruiter read-scope guidance](requirements/UC06_SCOPE_GUIDANCE.md) retains the existing single-organization role policy and specifies the explicit BDD correction, preserved denial/filter checks and required corrected-SHA evidence. Umut's QA review and implementation remain pending.
- **Analysis inputs:** [Data, role, and API analysis](ANALYSIS.md), [workflow scope](reports/oguzhan/WEEK_01_SCOPE.md), [Week 2 workflow analysis](reports/oguzhan/WEEK_02_WORKFLOW.md), [frontend user flows](frontend/FRONTEND_USER_FLOWS.md), [mockup brief](frontend/MOCKUP_BRIEF.md), and [UI Spec Lite](frontend/UI_SPEC_LITE.md).
- **Analysis report:** The [requirements analysis report](CMPE331/REQUIREMENTS_ANALYSIS_REPORT.md) and [model sources](analysis/) are in this working tree. The 18 October [closure report](reports/closure/WEEK_02_CLOSURE_2026-10-18.md) records the branch status as of that date; current branch and acceptance status are verified separately.
- **Course plan diagrams:** [PERT](CMPE331/pert_chart.plantuml) and [Gantt](CMPE331/gantt_chart.plantuml) are preserved as the schedule baseline. The current target is the [AWS capability diagram](design/arch/TARGET_DEPLOYMENT.puml); the [GCP cloud architecture](reports/emirhan/EMIRHAN_CLOUD_ARCHITECTURE.puml) is a historical design. Previously generated analysis SVG/PDF outputs do not reflect the AWS transition; read the [analysis index](analysis/README.md) for current model sources.

## Weekly Work and Evidence

For Sunday integration and weekly evaluation, the PM can run the root
[KONTROL.md](../KONTROL.md) instruction by saying **“Apply KONTROL.md”** (**“KONTROL.md'yi uygula”**).
PRs and personal branches are first collected on the `docs/weekly-pm-control` integration
branch; checks, the closure report, the next week's plan, and the backlog
are prepared on this branch. After the PM's explicit final approval, the result is merged
into `main` via PR; the integration branch is preserved.
Issue/Project updates and internal team reviewer requests are part of this flow;
merging open personal PRs into the integration branch awaits the PM's per-PR decision,
while promotion to `main` awaits separate batch approval.

Keep next week's tasks under `reports/backlog/WEEK_XX_BACKLOG.md` using the
[weekly backlog template](reports/WEEKLY_BACKLOG_TEMPLATE.md). The PM team plan carries goals and
priorities, while the backlog carries acceptance/test details, effort,
dependencies, and GitHub evidence using the same task IDs. For personal reports,
use the [weekly report template](reports/WEEKLY_REPORT_TEMPLATE.md).

| Period | Plan and owner records | Closure / test evidence |
|---|---|---|
| Week 1 | [Backlog](reports/backlog/WEEK_01_BACKLOG.md), [workflow scope](reports/oguzhan/WEEK_01_SCOPE.md) | [Closure](reports/closure/WEEK_01_CLOSURE_REPORT.md), [QA report](reports/umut/WeekOneReport.md) |
| Week 2 | [Efe](reports/efe/WEEK_02_EFE.md), [Barkın](reports/barkin/WEEK_02_BARKIN.md), [Oğuzhan](reports/oguzhan/WEEK_02_WORKFLOW.md), [Kaan](reports/kaan/WEEK_02_DECISIONS.md), [Emirhan](reports/emirhan/EMIRHAN_WEEK_02.md) | [16 October team status](reports/backlog/WEEK_02_TEAM_STATUS_2026-10-16.md), [18 October closure](reports/closure/WEEK_02_CLOSURE_2026-10-18.md), [QA traceability](reports/umut/WeekTwoTraceability.md) |
| Week 3 | [Kickoff and acceptance plan](reports/weekly_plan/WEEK_03_PLAN.md), [Efe](reports/efe/WEEK_03_REPORT.md), [Oğuzhan](reports/oguzhan/WEEK_03_REPORT.md), [Barkın](reports/barkin/WEEK_03_REPORT.md), [Kaan](reports/kaan/WEEK_03_REPORT.md), [Umut QA](reports/umut/WeekThreeQAReport.md) | [25 October closure](reports/closure/WEEK_03_CLOSURE_2026-10-25.md); Kaan's report is in integration awaiting merge to `main`; Emirhan's Week 3 report could not be verified. |
| Week 4 | [Team plan](reports/weekly_plan/WEEK_04_PLAN.md), [backlog](reports/backlog/WEEK_04_BACKLOG.md) | To be updated with actual evidence during the 1 November review. |
| Week 5 | [Efe application/upload report](reports/efe/WEEK_05_REPORT.md), [review handoff package](reports/efe/W5_REVIEW_HANDOFF.md), [personnel targets](PERSONEL_PLAN.md) | Local implementation/test evidence; AWS-02 live acceptance and shared decision gates remain open. |
| Weeks 5–9 | [Current project/AWS task plan](PROJECT_PLAN.md), [personnel targets](PERSONEL_PLAN.md) | AWS-01 6 November setup target; subsequent weeks tracked via AWS-02–05. Actual person/week acceptance evidence is tracked in the respective owner's report. |

Before starting work each week, every team member opens their weekly plan under
`reports/<name>/WEEK_XX_REPORT.md` and updates it as work progresses.
Use the [report template](reports/WEEKLY_REPORT_TEMPLATE.md); folder names
and required evidence fields are defined in the root [AGENTS.md](../AGENTS.md) file. Topic-based
reports from earlier weeks remain as historical evidence.

## Implementation References

- **Canonical audit — AUDIT-DELIVERY-01 / #89:** [PM decisions and delivery handoff](architecture/CANONICAL_AUDIT_DELIVERY.md) records bounded independent materialization, stable and legacy identities, explicit management-command actors and visible per-event failures. Emirhan/Kaan/Umut review, implementation and runtime acceptance remain pending.
- **Initial administrator — DEL-08-01 / #84:** [Operator procedure and index/privilege handoff](operations/ADMIN_BOOTSTRAP.md). Local command and synthetic verification are separate from authorized runtime provisioning and independent acceptance.
- **EC2 release — #102 / #75:** [Release composition, secret delivery and verification runbook](operations/EC2_RELEASE_RUNBOOK.md). Draft procedure; deployment and acceptance remain separately authorized.
- **Runtime index readiness — DEL-08 / #75:** [Controlled setup and read-only HTTP checks](operations/RUNTIME_INDEX_SETUP.md). Prepare the fixed manifest before opening application/candidate routes; setup and live permission acceptance remain separate.
- **Synthetic cleanup — AWS-SHARED-05 / #146:** [API write quiescence and evidence gates](operations/CLEANUP_API_QUIESCENCE.md) covers ingress, API drain, and datastore settlement before inventory.
- **Staging deployment record — DEL-08-05 / #144:** [#141 storage and #156 runtime-host stacks, 18 November 2026](operations/STAGING_DEPLOYMENT_RECORD.md). Change sets, pinned sources, outputs, simulated runtime permissions and open handoffs; not release or runtime acceptance.
- **Candidate own-status runtime — DEL-09-05 / #127:** [SES composition and operator handoff](operations/CANDIDATE_ACCESS_RUNTIME.md). Explicit opt-in, reviewed secrets/SES/index/proxy inputs and independent live acceptance remain separate from offline runtime tests.
- **Synthetic cleanup operating procedure — AWS-SHARED-05 / #146:** [Fence, settlement, inventory, deletion and operator access](operations/CLEANUP_OPERATING_PROCEDURE.md). A proposal; identity creation, cleanup execution and independent verification remain separately approved.
- **Synthetic cleanup S3 PUT settlement test plan — CLN-01 / #229:** [Isolated synthetic tests and candidate settlement paths](operations/CLEANUP_S3_PUT_SETTLEMENT_TEST_PLAN.md). A proposal; test resources, logging and execution remain separately approved.
- **Synthetic cleanup delivery handoff — #146 / #98:** [Decision evidence and separately scoped follow-up tasks](operations/CLEANUP_DELIVERY_HANDOFF.md), including pending access, settlement, implementation and independent-verification gates.
- **Frontend:** [API integration guide](frontend/FRONTEND_API_INTEGRATION.md), [user flows](frontend/FRONTEND_USER_FLOWS.md), [mockup brief](frontend/MOCKUP_BRIEF.md), [UI Spec Lite](frontend/UI_SPEC_LITE.md).
- **AI/PDF:** [Security and data boundaries](ai/AI_PDF_BOUNDARIES.md), [profile and assessment schema](ai/PROFILE_ASSESSMENT_SCHEMA.md), [Week 2 decisions](reports/kaan/WEEK_02_DECISIONS.md).
- **DevOps:** [Cloud architecture](reports/emirhan/EMIRHAN_CLOUD_ARCHITECTURE.md), [CI and quality plan](reports/emirhan/EMIRHAN_CI_QUALITY_PLAN.md), [OIDC staging runbook](reports/emirhan/EMIRHAN_OIDC_RUNBOOK.md), [Project backlog import data](planning/PROJECT_BACKLOG_IMPORT.json).
- **SES notifications — NOTIFY-DELIVERY-01 / #90:** [PM decisions and runtime handoff](architecture/SES_NOTIFICATION_DELIVERY.md) records separate code/status senders, an independent same-host notification process, explicit acceptance/unknown states and audited operator reconciliation. Emirhan's review, API/UI alignment, implementation and live acceptance remain pending.
- **AWS-02 technical review:** [Emirhan upload/worker decision package](architecture/AWS_UPLOAD_WORKER_REVIEW.md); related to W5 code PR #57 and shared decision PR #55, awaiting live acceptance.
- **Testing:** [Week 1 QA](reports/umut/WeekOneReport.md) and [Week 2 requirement/test traceability](reports/umut/WeekTwoTraceability.md).

Keep documents whose filenames contain a member's name, as well as weekly
status, decision, QA, or workflow records with an explicitly identified owner, under `reports/<name>/`.
Frontend flow, design, and integration artifacts stay under `frontend/`; personal
weekly reports stay in the member's folder; [backlog](reports/backlog/) and
[closure](reports/closure/) records stay in their respective folders. The requirements
specification is under `planning/`, the analysis report is under `CMPE331/`, and team status reports
are under `reports/`.
Preserve dated reports as historical records. When a current decision or open task
changes, update the relevant primary plan/contract and the navigation in this index together.
