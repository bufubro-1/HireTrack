# HireTrack — Project Plan and Canonical Schedule

**Updated:** 6 November 2026 (AWS-PLAN-02; setup today and Week 5–9 deliverables)
**Decision owner:** Efe Emin Uzundemir

The previous v1.0 schedule of this file conflicted with the [PERT network](CMPE331/pert_chart.plantuml), [Gantt chart](CMPE331/gantt_chart.plantuml), and [personnel plan](PERSONEL_PLAN.md) regarding the analysis baseline, design start, and critical path. Efe approved the **PERT/Gantt schedule as canonical** in the 18 October working session. The previous version is preserved in Git history; the PERT network is authoritative for current dependencies and the critical path, and the Gantt chart is authoritative for activity dates.

| Checkpoint | Current baseline |
|---|---|
| Requirements definition | 5–9 October work; 11 October course submission |
| Analysis and workflow | 12–16 October work; 18 October 23:59 course submission |
| Architecture, API/UI, and CI foundation | 19–23 October work; 19–25 October Week 3 check |
| AWS-01 setup and staging verification of working version | **6 November, target completion today**; completion evidence pending |
| AWS-02 upload contract and live integration | 6–13 November; provider-independent development/testing continues in parallel |
| Design report | 15 November 23:59 |
| Test report | 29 November 23:59 (updated 19 November 2026 from 22 November 23:59) |
| Codebase | 30 November 23:59 |
| Baseline critical path | `A → B → C → D → F → H → I`; AWS-01/02 are additional prerequisites for the G live integration gate |

For work packages and ownership, the current AWS task table below, the [WBS](planning/WBS.md), and the [personnel plan](PERSONEL_PLAN.md) are read together; the [Week 4 plan](reports/weekly_plan/WEEK_04_PLAN.md) is a historical record. The course's report, diagram, testing, and PR review requirements are defined in the [syllabus](CMPE331/syllabus.md). Selecting a canonical schedule does not substitute for acceptance or external submission evidence of a milestone.

## AWS Transition — 6 November 2026 / AWS-DOC-01

The current cloud target is AWS; service selection is left open. The [transition record](architecture/AWS_TRANSITION.md) is the current technical and management source. W4-06 / [Issue #26](https://github.com/bufubro-1/HireTrack/issues/26), DEP-01, and upload/security dependencies are not considered closed; historical weekly effort and GCP acceptance records are neither AWS estimates nor AWS evidence.

**6 November implementation guidance — AWS-PLAN-02:** The user reported that they will finish the AWS setup today and that implementation is underway. The target for AWS-01 is therefore **end of day 6 November**; this target is not evidence of completed setup/deployment. Efe and Emirhan record the service/region/budget decision on the same day before setup. Service selections, resource IDs, URLs, or test results are not fabricated by this plan. This documentation task updates only the plans; the team's implementation and live evidence are tracked separately.

## AWS Tasks and Subsequent Weeks

This table is the AWS task record for Weeks 5–9; the same task IDs are used when opening a new weekly plan/backlog. All product/API/UI/workflow/AI/QA deliverables in the personnel plan continue. Date ranges are target calendar windows, not person-day effort estimates; the weekly capacity of 15–20 hours per person and actual effort are monitored by the owners.

| Task / period | Single owner; contribution and review | Deliverable | Prerequisite | Acceptance / evidence |
|---|---|---|---|---|
| **AWS-01 — 6 November / Week 5** | **Emirhan**; Efe API/Atlas, Barkın frontend, Umut verification | Service/region/budget record; account and least-privilege deploy/runtime IAM/OIDC, private object store, secrets, network, and log configuration; manual AWS deployment path and staging deployment of current working API/frontend version | Efe/Emirhan service decision and authorized access; deployable current source commit | Decision/CI-deploy run and SHA; TLS, Atlas `ok/connected`, SPA route and CORS; no secrets in frontend/logs. Upload/AI features not yet developed are not considered accepted |
| **AWS-02 — 6–13 November / Weeks 5–6** | **Efe**; Emirhan security/deploy, Barkın client, Kaan PDF/AI, Umut testing | Aligning AWS object store and upload contract with existing API/UI/AI implementation; access/retention decisions, version binding, interruption recovery; current AWS architecture diagrams and 15 November design report input | Local/synthetic development in parallel with current contract; AWS-01 and reviewed AWS upload contract for live verification | Application → authorized upload → actual bytes/MIME/signature/SHA-256 → extraction from the exact verified object; idempotent retry and error tests. Kaan verifies application preservation on failure, Barkın verifies all required signed headers, Emirhan verifies private access/secret/log boundaries |
| **AWS-03 — 16–20 November; report 22 November / Week 7** | **Umut**; Emirhan security/SonarCloud/k6, all product owners integration | End-to-end BDD, RBAC/regression, upload/AI interruption, and performance/security tests on working AWS staging; test report | AWS-02's **13 November** staging interim delivery and relevant working workflow/scorecard/notification APIs/UIs; testing runs in parallel on ready components | Environment/SHA, actual PASS/FAIL/PENDING and measurements; 401/403/resource scope, upload rejection/retry, AI human decision boundary, sanitization, and recovery evidence |
| **AWS-04 — 23–27 November; acceptance 29 November / Week 8** | **Emirhan**; Efe freeze/demo coordination, Barkın/Kaan/Oğuzhan demo, Umut regression | AWS demo release, rollback runbook and rehearsal to previous working application version; critical fixes, **27 November code freeze**, weekend acceptance/report | Evaluation of AWS-03 results and resolution of open critical defects | API/frontend demo and rollback records of the same version; synthetic demo, regression, and performance evidence; visible record of open risks |
| **AWS-05 — 30 November / Week 9** | **Efe**; Emirhan deployment/access, other owners their respective delivery evidence | Final code and release record, AWS access/health verification, linking test and architecture evidence to closure | AWS-04 acceptance and required human reviews | Release/commit/PR, final health/access, test report, and closure links; external course submission remains the responsibility of an authorized human |

If AWS-01 cannot be completed today, Emirhan records the remaining work and blocker on the same day; Efe updates the impact on AWS-02 and live acceptance gates. If the AWS-02 13 November interim delivery slips, the 16 November live testing start and the impact on the 15/22 November reports are explicitly re-evaluated. Local/synthetic API/UI/AI/testing and provider-independent CI do not stop for this reason; failed or missing live evidence is never presented as passing.

PERT/Gantt now explicitly show activities AWS-01/02 and their dependencies on quality gate G; the original A–I activity durations and course submission dates are preserved. The baseline critical path is kept in the same record; a recalculated critical path or additional capacity guarantee is not claimed without measuring actual effort/delay in the new AWS tasks. Data migration needs and the GCP resource inventory are evaluated by Efe/Emirhan; migration, traffic switching, and GCP decommissioning require separate explicit decisions/authorizations. AWS-01–05 are plan targets; actual status and evidence are recorded in the respective owner's weekly report for the same week, shared decisions in the [decision queue](decisions.md), and in the relevant Issue/Project when authorized.

## AWS-PLAN-02 Document Verification — 6 November

- `python3 /tmp/hiretrack-check-aws-plan.py`: local temporary check passed; task IDs, Week 1–4 historical rows, Week 5 API/test/CI deliverables, links, PERT acyclicity, and Gantt workday/date alignments were verified.
- `git diff --check -- docs`: passed. Application code, API/CI, and existing remediation changes were preserved.
- `java -Djava.awt.headless=true -jar /tmp/hiretrack-aws-plan-plantuml.jar -checkonly docs/CMPE331/pert_chart.plantuml docs/CMPE331/gantt_chart.plantuml`: passed. The SHA-256 digest of the official PlantUML v1.2025.10 download was verified; the tool was not added to repository dependencies.
- The same sources were rendered with `-tsvg` and `-tpng -o /tmp/hiretrack-aws-plan-diagrams`; both PNGs were visually inspected. Outputs reside only in the temporary directory; historical analysis SVGs/PDFs were not modified.
- These are document/schedule checks; they do not constitute actual AWS setup, live testing, or product acceptance. Application tests were not re-run for this change. Service decisions and live acceptance evidence are awaited from the respective owners.
